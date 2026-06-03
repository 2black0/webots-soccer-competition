import os
import ast
import json
import shutil
import sqlite3
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional, List

from fastapi import FastAPI, Request, Response, Form, UploadFile, File, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

try:
    from app.database import get_db_connection, hash_pass
except ImportError:
    from database import get_db_connection, hash_pass

app = FastAPI(title="RCJ Soccer Sim Online Competition")

# Paths
BASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BASE_DIR.parent
TEMPLATES_DIR = BASE_DIR / "app" / "templates"
STATIC_DIR = BASE_DIR / "app" / "static"
UPLOADS_DIR = BASE_DIR / "uploads"
RUNTIME_DIR = BASE_DIR / "runtime"
RESULTS_DIR = BASE_DIR / "results"

# Create directories
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# Mount static and templates
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Pydantic Schemas for API
class LoginRequest(BaseModel):
    email: str
    password: str

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str
    team_id: Optional[int] = None

class TeamCreate(BaseModel):
    name: str
    institution: Optional[str] = None

class MatchCreate(BaseModel):
    code: str
    blue_team_id: int
    yellow_team_id: int
    scheduled_at: Optional[str] = None

class MarkFailedRequest(BaseModel):
    reason: str

class StreamUrlRequest(BaseModel):
    stream_url: str

class ResetRequest(BaseModel):
    mode: str = "soft"

class FakeLiveStateRequest(BaseModel):
    status: str
    blue_score: int
    yellow_score: int
    elapsed_seconds: float
    remaining_seconds: float
    last_event: str

class FakeResultRequest(BaseModel):
    blue_score: int
    yellow_score: int
    winner_color: str

def set_ready_state(conn, match_id, team_id, is_ready, ready_at):
    cursor = conn.cursor()
    cursor.execute("UPDATE ready_states SET is_ready = ?, ready_at = ? WHERE match_id = ? AND team_id = ?", (is_ready, ready_at, match_id, team_id))
    if cursor.rowcount == 0:
        cursor.execute("INSERT INTO ready_states (match_id, team_id, is_ready, ready_at) VALUES (?, ?, ?, ?)", (match_id, team_id, is_ready, ready_at))

def update_match_status(conn, match_id: int, force: bool = False):
    match = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
    if not match:
        return
        
    if not force and match["status"] not in ["CREATED", "WAITING_UPLOAD", "WAITING_READY", "READY_FOR_JUDGE"]:
        return
        
    blue_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND color = 'blue' AND status = 'VALID'", (match_id,)).fetchone()
    yellow_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND color = 'yellow' AND status = 'VALID'", (match_id,)).fetchone()
    
    if not blue_sub or not yellow_sub:
        new_status = "WAITING_UPLOAD"
    else:
        blue_ready = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match_id, match["blue_team_id"])).fetchone()
        yellow_ready = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match_id, match["yellow_team_id"])).fetchone()
        
        b_r = blue_ready["is_ready"] == 1 if blue_ready else False
        y_r = yellow_ready["is_ready"] == 1 if yellow_ready else False
        
        if b_r and y_r:
            new_status = "READY_FOR_JUDGE"
        else:
            new_status = "WAITING_READY"
            
    if match["status"] != new_status:
        conn.execute("UPDATE matches SET status = ? WHERE id = ?", (new_status, match_id))

# Resolve match by ID or Code
def get_match_by_id_or_code(conn, identifier: str):
    if identifier.isdigit():
        return conn.execute("SELECT * FROM matches WHERE id = ?", (int(identifier),)).fetchone()
    else:
        return conn.execute("SELECT * FROM matches WHERE code = ?", (identifier,)).fetchone()

def get_match_with_teams(conn, identifier: str):
    if identifier.isdigit():
        return conn.execute("""
            SELECT m.*, 
                   t_blue.name as blue_name, 
                   t_yellow.name as yellow_name
            FROM matches m
            JOIN teams t_blue ON m.blue_team_id = t_blue.id
            JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
            WHERE m.id = ?
        """, (int(identifier),)).fetchone()
    else:
        return conn.execute("""
            SELECT m.*, 
                   t_blue.name as blue_name, 
                   t_yellow.name as yellow_name
            FROM matches m
            JOIN teams t_blue ON m.blue_team_id = t_blue.id
            JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
            WHERE m.code = ?
        """, (identifier,)).fetchone()

# Helper to validate Python code with AST
def validate_python_code(code_text: str) -> tuple[bool, str]:
    if not code_text.strip():
        return False, "File content is empty."
    
    try:
        compile(code_text, "<string>", "exec")
    except SyntaxError as e:
        return False, f"Syntax Error: {e.msg} at line {e.lineno}"
    
    # Check imports using AST based on Section 16 of web.md
    forbidden = {"os", "sys", "subprocess", "socket", "shutil", "pathlib", "requests", "urllib", "http", "ftplib", "multiprocessing", "threading"}
    try:
        tree = ast.parse(code_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    base_module = alias.name.split('.')[0]
                    if base_module in forbidden:
                        return False, f"Import error: Module '{base_module}' is not allowed for security reasons."
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    base_module = node.module.split('.')[0]
                    if base_module in forbidden:
                        return False, f"Import error: Module '{base_module}' is not allowed for security reasons."
    except Exception as e:
        return False, f"AST Parsing failed: {str(e)}"
        
    return True, "Code validation successful."

# Dynamic Participant template compiler & zip tool
def create_template_zip():
    template_dir = ROOT_DIR / "participant_template"
    template_dir.mkdir(parents=True, exist_ok=True)
    (template_dir / "worlds").mkdir(exist_ok=True)
    (template_dir / "controllers" / "my_robot").mkdir(parents=True, exist_ok=True)
    
    src_world = ROOT_DIR / "worlds" / "soccer_1v1.wbt"
    if src_world.exists():
        shutil.copy2(src_world, template_dir / "worlds" / "soccer_1v1_practice.wbt")
        
    src_robot = STATIC_DIR / "robot1.py"
    if src_robot.exists():
        shutil.copy2(src_robot, template_dir / "controllers" / "my_robot" / "robot1.py")
        
    with open(template_dir / "README.md", "w") as f:
        f.write("# RCJ Soccer Sim Participant Template\n\nRun worlds/soccer_1v1_practice.wbt in Webots to test your controller robot1.py.\n")
        
    with open(template_dir / "rules.md", "w") as f:
        f.write("# RCJ Soccer Sim 1v1 Rules\n\n1. One robot per team.\n2. Do not use forbidden python libraries.\n")
        
    try:
        shutil.make_archive(str(STATIC_DIR / "participant_template"), 'zip', str(template_dir))
        print("[Startup] Created participant_template.zip successfully.")
    except Exception as e:
        print(f"[Startup] Error creating participant_template.zip: {e}")

@app.on_event("startup")
def startup_event():
    create_template_zip()

# Authentication Dependency
def get_current_user(request: Request):
    user_id = request.cookies.get("session_user_id")
    if not user_id:
        return None
    conn = get_db_connection()
    user = conn.execute("SELECT users.*, teams.name as team_name FROM users LEFT JOIN teams ON users.team_id = teams.id WHERE users.id = ?", (user_id,)).fetchone()
    conn.close()
    return user

@app.get("/", response_class=HTMLResponse)
async def index(request: Request, user = Depends(get_current_user)):
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if user["role"] == "admin":
        return RedirectResponse(url="/admin/dashboard", status_code=303)
    if user["role"] in ["judge", "juri"]:
        return RedirectResponse(url="/judge/dashboard", status_code=303)
    return RedirectResponse(url="/participant/dashboard", status_code=303)

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: Optional[str] = None):
    return templates.TemplateResponse("login.html", {"request": request, "error": error})

@app.post("/login")
async def login(response: Response, email: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    hashed = hash_pass(password)
    user = conn.execute("SELECT * FROM users WHERE email = ? AND password_hash = ?", (email, hashed)).fetchone()
    conn.close()
    
    if not user:
        return RedirectResponse(url="/login?error=Invalid email or password", status_code=303)
        
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="session_user_id", value=str(user["id"]), path="/", httponly=True)
    return response

@app.get("/logout")
async def logout(response: Response):
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(key="session_user_id", path="/")
    return response

# ADMIN PAGES & FORM HANDLERS
@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request, user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        return RedirectResponse(url="/login", status_code=303)
        
    conn = get_db_connection()
    users = conn.execute("SELECT u.*, t.name as team_name FROM users u LEFT JOIN teams t ON u.team_id = t.id").fetchall()
    teams = conn.execute("SELECT * FROM teams").fetchall()
    matches = conn.execute("""
        SELECT m.*, 
               t_blue.name as blue_name, 
               t_yellow.name as yellow_name
        FROM matches m
        JOIN teams t_blue ON m.blue_team_id = t_blue.id
        JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
        ORDER BY m.id DESC
    """).fetchall()
    conn.close()
    
    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "user": user,
        "users": users,
        "teams": teams,
        "matches": matches
    })

@app.post("/admin/users")
async def admin_create_user_form(name: str = Form(...), email: str = Form(...), password: str = Form(...), role: str = Form(...), team_id: Optional[int] = Form(None), user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    t_id = None if not team_id or team_id == 0 else team_id
    try:
        conn.execute("""
            INSERT INTO users (name, email, password_hash, role, team_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, hash_pass(password), role, t_id, now))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return RedirectResponse(url="/admin/dashboard?error=Email already registered.", status_code=303)
    conn.close()
    return RedirectResponse(url="/admin/dashboard?success=User created successfully.", status_code=303)

@app.post("/admin/teams")
async def admin_create_team_form(name: str = Form(...), institution: Optional[str] = Form(None), user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    conn.execute("""
        INSERT INTO teams (name, institution, created_at)
        VALUES (?, ?, ?)
    """, (name, institution, now))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/admin/dashboard?success=Team created successfully.", status_code=303)

@app.post("/admin/matches")
async def admin_create_match_form(code: str = Form(...), blue_team_id: int = Form(...), yellow_team_id: int = Form(...), user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    try:
        conn.execute("""
            INSERT INTO matches (code, blue_team_id, yellow_team_id, status, created_at)
            VALUES (?, ?, ?, 'WAITING_UPLOAD', ?)
        """, (code, blue_team_id, yellow_team_id, now))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return RedirectResponse(url="/admin/dashboard?error=Match code already exists.", status_code=303)
    conn.close()
    return RedirectResponse(url="/admin/dashboard?success=Match created successfully.", status_code=303)

# PARTICIPANT PAGES
@app.get("/participant/dashboard", response_class=HTMLResponse)
async def participant_dashboard(request: Request, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        return RedirectResponse(url="/login", status_code=303)
        
    conn = get_db_connection()
    team_id = user["team_id"]
    
    matches_raw = conn.execute("""
        SELECT m.*, 
               t_blue.name as blue_name, 
               t_yellow.name as yellow_name
        FROM matches m
        JOIN teams t_blue ON m.blue_team_id = t_blue.id
        JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
        WHERE m.blue_team_id = ? OR m.yellow_team_id = ?
        ORDER BY m.id DESC
    """, (team_id, team_id)).fetchall()
    
    matches = []
    for m in matches_raw:
        m_dict = dict(m)
        color = "blue" if m["blue_team_id"] == team_id else "yellow"
        m_dict["your_color"] = color
        
        sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (m["id"], team_id, color)).fetchone()
        m_dict["has_uploaded"] = sub is not None
        m_dict["upload_status"] = sub["status"] if sub else "No Upload"
        
        ready = conn.execute("SELECT * FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], team_id)).fetchone()
        m_dict["is_ready"] = ready["is_ready"] == 1 if ready else False
        
        matches.append(m_dict)
        
    conn.close()
    return templates.TemplateResponse("participant_dashboard.html", {
        "request": request,
        "user": user,
        "matches": matches
    })

@app.get("/participant/matches/{match_code}", response_class=HTMLResponse)
async def participant_match_detail(request: Request, match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        return RedirectResponse(url="/login", status_code=303)
        
    conn = get_db_connection()
    team_id = user["team_id"]
    
    match = get_match_with_teams(conn, match_code)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found or unauthorized.")
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    
    sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    
    ready = conn.execute("SELECT * FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], team_id)).fetchone()
    is_ready = ready["is_ready"] == 1 if ready else False
    
    opp_team_id = match["yellow_team_id"] if color == "blue" else match["blue_team_id"]
    opp_color = "yellow" if color == "blue" else "blue"
    opp_ready = conn.execute("SELECT * FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], opp_team_id)).fetchone()
    opp_is_ready = opp_ready["is_ready"] == 1 if opp_ready else False
    
    conn.close()
    
    return templates.TemplateResponse("participant_match.html", {
        "request": request,
        "user": user,
        "match": match,
        "color": color,
        "submission": sub,
        "is_ready": is_ready,
        "opp_is_ready": opp_is_ready,
        "opp_color": opp_color
    })

@app.post("/participant/matches/{match_code}/upload")
async def participant_upload_code(match_code: str, file: UploadFile = File(...), user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    team_id = user["team_id"]
    
    match = get_match_by_id_or_code(conn, match_code)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    if match["status"] in ["RUNNING", "FINISHED"]:
        conn.close()
        return RedirectResponse(url=f"/participant/matches/{match_code}?error=Match simulation already active or finished.", status_code=303)
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    
    content = await file.read()
    code_text = content.decode("utf-8")
    
    if not file.filename.endswith(".py"):
        conn.close()
        return RedirectResponse(url=f"/participant/matches/{match_code}?error=Only Python .py files are supported.", status_code=303)
        
    if len(content) > 1024 * 1024:
        conn.close()
        return RedirectResponse(url=f"/participant/matches/{match_code}?error=File exceeds 1MB limit.", status_code=303)
        
    is_valid, validation_msg = validate_python_code(code_text)
    sub_status = "VALID" if is_valid else "INVALID"
    
    dest_dir = UPLOADS_DIR / match["code"] / color
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / "robot1.py"
    
    with open(dest_path, "w") as f:
        f.write(code_text)
        
    now = datetime.now().isoformat()
    
    existing_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    if existing_sub:
        conn.execute("""
            UPDATE submissions 
            SET file_path = ?, original_filename = ?, status = ?, validation_message = ?, uploaded_at = ?
            WHERE id = ?
        """, (str(dest_path), file.filename, sub_status, validation_msg, now, existing_sub["id"]))
    else:
        conn.execute("""
            INSERT INTO submissions (match_id, team_id, color, file_path, original_filename, status, validation_message, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (match["id"], team_id, color, str(dest_path), file.filename, sub_status, validation_msg, now))
        
    set_ready_state(conn, match["id"], team_id, 0, now)
    update_match_status(conn, match["id"])
    
    conn.commit()
    conn.close()
    
    if not is_valid:
        return RedirectResponse(url=f"/participant/matches/{match_code}?error={validation_msg}", status_code=303)
        
    return RedirectResponse(url=f"/participant/matches/{match_code}?success=Controller uploaded and validated successfully.", status_code=303)

@app.post("/participant/matches/{match_code}/ready")
async def participant_ready(match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    team_id = user["team_id"]
    
    match = get_match_by_id_or_code(conn, match_code)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    
    sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    if not sub or sub["status"] != "VALID":
        conn.close()
        return RedirectResponse(url=f"/participant/matches/{match_code}?error=You must upload a valid script before setting Ready.", status_code=303)
        
    now = datetime.now().isoformat()
    set_ready_state(conn, match["id"], team_id, 1, now)
    update_match_status(conn, match["id"])
        
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/participant/matches/{match_code}", status_code=303)

@app.post("/participant/matches/{match_code}/unready")
async def participant_unready(match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    team_id = user["team_id"]
    
    match = get_match_by_id_or_code(conn, match_code)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    if match["status"] in ["RUNNING", "FINISHED"]:
        conn.close()
        return RedirectResponse(url=f"/participant/matches/{match_code}?error=Cannot change ready state now.", status_code=303)
        
    now = datetime.now().isoformat()
    set_ready_state(conn, match["id"], team_id, 0, now)
    update_match_status(conn, match["id"])
    
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/participant/matches/{match_code}", status_code=303)

# JUDGE PAGES
@app.get("/judge/dashboard", response_class=HTMLResponse)
async def judge_dashboard(request: Request, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        return RedirectResponse(url="/login", status_code=303)
        
    conn = get_db_connection()
    matches_raw = conn.execute("""
        SELECT m.*, 
               t_blue.name as blue_name, 
               t_yellow.name as yellow_name
        FROM matches m
        JOIN teams t_blue ON m.blue_team_id = t_blue.id
        JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
        ORDER BY m.id DESC
    """).fetchall()
    
    matches = []
    for m in matches_raw:
        m_dict = dict(m)
        
        b_ready = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], m["blue_team_id"])).fetchone()
        m_dict["blue_ready"] = b_ready["is_ready"] == 1 if b_ready else False
        
        y_ready = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], m["yellow_team_id"])).fetchone()
        m_dict["yellow_ready"] = y_ready["is_ready"] == 1 if y_ready else False
        
        matches.append(m_dict)
        
    conn.close()
    return templates.TemplateResponse("judge_dashboard.html", {
        "request": request,
        "user": user,
        "matches": matches
    })

@app.get("/judge/matches/{match_code}", response_class=HTMLResponse)
async def judge_match_detail(request: Request, match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        return RedirectResponse(url="/login", status_code=303)
        
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_code)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    blue_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'blue'", (match["id"], match["blue_team_id"])).fetchone()
    blue_ready_state = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], match["blue_team_id"])).fetchone()
    blue_ready = blue_ready_state["is_ready"] == 1 if blue_ready_state else False
    
    yellow_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'yellow'", (match["id"], match["yellow_team_id"])).fetchone()
    yellow_ready_state = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], match["yellow_team_id"])).fetchone()
    yellow_ready = yellow_ready_state["is_ready"] == 1 if yellow_ready_state else False
    
    conn.close()
    
    return templates.TemplateResponse("judge_match.html", {
        "request": request,
        "user": user,
        "match": match,
        "blue_sub": blue_sub,
        "blue_ready": blue_ready,
        "yellow_sub": yellow_sub,
        "yellow_ready": yellow_ready
    })

@app.post("/judge/matches/{match_code}/start")
async def judge_start_match(match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_code)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    # Ubah status ke PREPARING
    conn.execute("UPDATE matches SET status = 'PREPARING' WHERE id = ?", (match["id"],))
    conn.commit()
        
    match_info = {
        "match_id": match["code"],
        "blue": {
            "team_id": match["blue_team_id"],
            "team_name": match["blue_name"],
            "controller_path": "controllers/rcj_soccer_team_blue/robot1.py"
        },
        "yellow": {
            "team_id": match["yellow_team_id"],
            "team_name": match["yellow_name"],
            "controller_path": "controllers/rcj_soccer_team_yellow/robot1.py"
        },
        "duration_seconds": 20,
        "status": "READY_TO_RUN"
    }
    
    with open(RUNTIME_DIR / "current_match.json", "w") as f:
        json.dump(match_info, f, indent=2)
        
    prepare_cmd = ["python3", str(ROOT_DIR / "scripts" / "competition_prepare_match.py"), match["code"]]
    prep_res = subprocess.run(prepare_cmd, capture_output=True, text=True)
    if prep_res.returncode != 0:
        conn.close()
        return RedirectResponse(url=f"/judge/matches/{match_code}?error=Preparation failed: {prep_res.stderr}", status_code=303)
        
    run_script = str(ROOT_DIR / "scripts" / "competition_run_match.py")
    subprocess.Popen(["python3", run_script])
    
    now = datetime.now().isoformat()
    conn.execute("UPDATE matches SET status = 'READY_TO_RUN', started_at = ? WHERE id = ?", (now, match["id"]))
    conn.commit()
    conn.close()
    
    return RedirectResponse(url=f"/judge/matches/{match_code}?success=Match simulation prepared successfully. Running Webots...", status_code=303)

@app.post("/judge/matches/{match_code}/reset")
async def judge_reset_match(match_code: str, mode: str = Form("soft"), user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_code)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    reset_cmd = ["python3", str(ROOT_DIR / "scripts" / "competition_reset_match.py")]
    subprocess.run(reset_cmd, capture_output=True)
    
    res_dir = RESULTS_DIR / match["code"]
    if res_dir.exists():
        shutil.rmtree(res_dir)
        
    if mode == "hard":
        conn.execute("DELETE FROM submissions WHERE match_id = ?", (match["id"],))
        conn.execute("UPDATE ready_states SET is_ready = 0 WHERE match_id = ?", (match["id"],))
        shutil.rmtree(UPLOADS_DIR / match["code"], ignore_errors=True)
        conn.execute("UPDATE matches SET status = 'WAITING_UPLOAD', blue_score = 0, yellow_score = 0, winner_team_id = NULL, started_at = NULL, finished_at = NULL WHERE id = ?", (match["id"],))
    else:
        conn.execute("UPDATE matches SET blue_score = 0, yellow_score = 0, winner_team_id = NULL, started_at = NULL, finished_at = NULL WHERE id = ?", (match["id"],))
        update_match_status(conn, match["id"], force=True)
        
    conn.commit()
    conn.close()
    
    return RedirectResponse(url=f"/judge/matches/{match_code}?success=Match has been reset (mode: {mode}).", status_code=303)

@app.post("/judge/matches/{match_code}/mark-running")
async def judge_mark_running(match_code: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_code)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    now = datetime.now().isoformat()
    conn.execute("UPDATE matches SET status = 'RUNNING', started_at = ? WHERE id = ?", (now, match["id"]))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f"/judge/matches/{match_code}?success=Match marked as RUNNING.", status_code=303)

@app.post("/judge/matches/{match_code}/stream")
async def judge_update_stream(match_code: str, stream_url: str = Form(...), user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    conn.execute("UPDATE matches SET stream_url = ? WHERE code = ?", (stream_url, match_code))
    conn.commit()
    conn.close()
    
    return RedirectResponse(url=f"/judge/matches/{match_code}?success=Stream URL updated.", status_code=303)

# WATCH PAGE
@app.get("/watch/{match_code}", response_class=HTMLResponse)
async def watch_match(request: Request, match_code: str, user = Depends(get_current_user)):
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_code)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    return templates.TemplateResponse("watch.html", {
        "request": request,
        "user": user,
        "match": match
    })

@app.get("/watch/{match_code}/live_state")
async def get_live_state(match_code: str):
    result_path = RESULTS_DIR / match_code / "result.json"
    if result_path.exists():
        try:
            with open(result_path, "r") as f:
                res_data = json.load(f)
                
            conn = get_db_connection()
            match = conn.execute("SELECT * FROM matches WHERE code = ?", (match_code,)).fetchone()
            if match and match["status"] == "RUNNING":
                blue_score = res_data.get("blue_score", 0)
                yellow_score = res_data.get("yellow_score", 0)
                winner_name = res_data.get("winner", "TIE")
                
                winner_team_id = None
                if winner_name == res_data.get("blue_team"):
                    winner_team_id = match["blue_team_id"]
                elif winner_name == res_data.get("yellow_team"):
                    winner_team_id = match["yellow_team_id"]
                    
                now = datetime.now().isoformat()
                conn.execute("""
                    UPDATE matches 
                    SET status = 'FINISHED', blue_score = ?, yellow_score = ?, winner_team_id = ?, finished_at = ?
                    WHERE id = ?
                """, (blue_score, yellow_score, winner_team_id, now, match["id"]))
                conn.commit()
            conn.close()
            
            res_data["status"] = "FINISHED"
            return res_data
        except Exception as e:
            pass
            
    live_state_path = RUNTIME_DIR / "live_state.json"
    if live_state_path.exists():
        try:
            with open(live_state_path, "r") as f:
                state_data = json.load(f)
            if state_data.get("match_id") == match_code:
                conn = get_db_connection()
                m = conn.execute("SELECT * FROM matches WHERE code = ?", (match_code,)).fetchone()
                if m and m["status"] in ["PREPARING", "READY_TO_RUN"] and state_data.get("status") == "RUNNING":
                    conn.execute("UPDATE matches SET status = 'RUNNING' WHERE id = ?", (m["id"],))
                    conn.commit()
                conn.close()
                return state_data
        except Exception as e:
            pass
            
    return {
        "match_id": match_code,
        "status": "WAITING",
        "blue_score": 0,
        "yellow_score": 0,
        "elapsed_seconds": 0,
        "remaining_seconds": 20,
        "last_event": "NONE"
    }


# JSON REST APIs (compliant with web/web.md specs)

@app.post("/api/auth/login")
async def api_login(data: LoginRequest, response: Response):
    conn = get_db_connection()
    hashed = hash_pass(data.password)
    user = conn.execute("SELECT id, name, email, role, team_id FROM users WHERE email = ? AND password_hash = ?", (data.email, hashed)).fetchone()
    conn.close()
    if not user:
        return JSONResponse(status_code=400, content={"ok": False, "error": "INVALID_AUTH", "message": "Invalid email or password"})
    response.set_cookie(key="session_user_id", value=str(user["id"]), path="/", httponly=True)
    return {"ok": True, "user": dict(user)}

@app.post("/api/auth/logout")
async def api_logout(response: Response):
    response.delete_cookie(key="session_user_id", path="/")
    return {"ok": True}

@app.get("/api/auth/me")
async def api_auth_me(user = Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "team_id": user["team_id"]
    }

@app.get("/api/admin/users")
async def api_admin_users(user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    users = conn.execute("SELECT id, name, email, role, team_id FROM users").fetchall()
    conn.close()
    return [dict(u) for u in users]

@app.post("/api/admin/users")
async def api_admin_create_user(data: UserCreate, user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (name, email, password_hash, role, team_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (data.name, data.email, hash_pass(data.password), data.role, data.team_id, now))
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
    conn.close()
    return {"ok": True, "user_id": user_id}

@app.get("/api/admin/teams")
async def api_admin_teams(user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    teams = conn.execute("SELECT id, name, institution FROM teams").fetchall()
    conn.close()
    return [dict(t) for t in teams]

@app.post("/api/admin/teams")
async def api_admin_create_team(data: TeamCreate, user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO teams (name, institution, created_at)
        VALUES (?, ?, ?)
    """, (data.name, data.institution, now))
    conn.commit()
    team_id = cursor.lastrowid
    conn.close()
    return {"ok": True, "team_id": team_id}

@app.post("/api/admin/matches")
async def api_admin_create_match(data: MatchCreate, user = Depends(get_current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    now = datetime.now().isoformat()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO matches (code, blue_team_id, yellow_team_id, status, created_at)
            VALUES (?, ?, ?, 'WAITING_UPLOAD', ?)
        """, (data.code, data.blue_team_id, data.yellow_team_id, now))
        conn.commit()
        match_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Match code already exists")
    conn.close()
    return {"ok": True, "match_id": match_id, "status": "WAITING_UPLOAD"}

@app.get("/api/participant/matches")
async def api_participant_matches(user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    team_id = user["team_id"]
    matches_raw = conn.execute("""
        SELECT m.*, 
               t_blue.name as blue_name, 
               t_yellow.name as yellow_name
        FROM matches m
        JOIN teams t_blue ON m.blue_team_id = t_blue.id
        JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
        WHERE m.blue_team_id = ? OR m.yellow_team_id = ?
        ORDER BY m.id DESC
    """, (team_id, team_id)).fetchall()
    
    result_list = []
    for m in matches_raw:
        color = "blue" if m["blue_team_id"] == team_id else "yellow"
        opp_team_id = m["yellow_team_id"] if color == "blue" else m["blue_team_id"]
        
        sub = conn.execute("SELECT status FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (m["id"], team_id, color)).fetchone()
        my_upload_status = sub["status"] if sub else None
        
        my_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], team_id)).fetchone()
        my_ready = my_ready_row["is_ready"] == 1 if my_ready_row else False
        
        opp_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], opp_team_id)).fetchone()
        opp_ready = opp_ready_row["is_ready"] == 1 if opp_ready_row else False
        
        result_list.append({
            "id": m["id"],
            "code": m["code"],
            "blue_team": m["blue_name"],
            "yellow_team": m["yellow_name"],
            "my_team": m["blue_name"] if color == "blue" else m["yellow_name"],
            "my_color": color,
            "status": m["status"],
            "my_upload_status": my_upload_status,
            "my_ready": my_ready,
            "opponent_ready": opp_ready,
            "stream_url": m["stream_url"]
        })
    conn.close()
    return result_list

@app.get("/api/participant/matches/{match_id}")
async def api_participant_match_detail(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    team_id = user["team_id"]
    match = get_match_with_teams(conn, match_id)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    opp_team_id = match["yellow_team_id"] if color == "blue" else match["blue_team_id"]
    
    sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    my_upload = {
        "status": sub["status"],
        "filename": sub["original_filename"],
        "uploaded_at": sub["uploaded_at"]
    } if sub else None
    
    my_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], team_id)).fetchone()
    my_ready = my_ready_row["is_ready"] == 1 if my_ready_row else False
    
    opp_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], opp_team_id, "yellow" if color == "blue" else "blue")).fetchone()
    opp_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], opp_team_id)).fetchone()
    opp_ready = opp_ready_row["is_ready"] == 1 if opp_ready_row else False
    
    result = None
    if match["status"] == "FINISHED":
        result = {
            "blue_score": match["blue_score"],
            "yellow_score": match["yellow_score"],
            "winner_team_id": match["winner_team_id"]
        }
        
    conn.close()
    return {
        "id": match["id"],
        "code": match["code"],
        "status": match["status"],
        "blue_team": match["blue_name"],
        "yellow_team": match["yellow_name"],
        "my_team": match["blue_name"] if color == "blue" else match["yellow_name"],
        "my_color": color,
        "my_upload": my_upload,
        "my_ready": my_ready,
        "opponent_status": {
            "uploaded": opp_sub is not None,
            "ready": opp_ready
        },
        "stream_url": match["stream_url"],
        "result": result
    }

@app.post("/api/participant/matches/{match_id}/upload")
async def api_participant_upload(match_id: str, file: UploadFile = File(...), user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    team_id = user["team_id"]
    match = get_match_by_id_or_code(conn, match_id)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    if match["status"] in ["RUNNING", "FINISHED"]:
        conn.close()
        return JSONResponse(status_code=400, content={"ok": False, "error": "LOCKED", "message": "Simulation is active or finished"})
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    content = await file.read()
    code_text = content.decode("utf-8")
    
    if not file.filename.endswith(".py"):
        conn.close()
        return JSONResponse(status_code=400, content={"ok": False, "error": "INVALID_FILE", "message": "File must be a Python .py file"})
        
    is_valid, validation_msg = validate_python_code(code_text)
    sub_status = "VALID" if is_valid else "INVALID"
    
    dest_dir = UPLOADS_DIR / match["code"] / color
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / "robot1.py"
    with open(dest_path, "w") as f:
        f.write(code_text)
        
    now = datetime.now().isoformat()
    existing_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    if existing_sub:
        conn.execute("""
            UPDATE submissions 
            SET file_path = ?, original_filename = ?, status = ?, validation_message = ?, uploaded_at = ?
            WHERE id = ?
        """, (str(dest_path), file.filename, sub_status, validation_msg, now, existing_sub["id"]))
    else:
        conn.execute("""
            INSERT INTO submissions (match_id, team_id, color, file_path, original_filename, status, validation_message, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (match["id"], team_id, color, str(dest_path), file.filename, sub_status, validation_msg, now))
        
    set_ready_state(conn, match["id"], team_id, 0, now)
    update_match_status(conn, match["id"])
    
    updated_match = conn.execute("SELECT status FROM matches WHERE id = ?", (match["id"],)).fetchone()
    status_str = updated_match["status"] if updated_match else "WAITING_READY"
    
    conn.commit()
    conn.close()
    
    if not is_valid:
        return JSONResponse(status_code=400, content={"ok": False, "error": "INVALID_CODE", "message": validation_msg})
        
    return {
        "ok": True,
        "submission": {
            "match_id": match["id"],
            "team_id": team_id,
            "color": color,
            "status": "VALID",
            "file_path": f"web/uploads/{match['code']}/{color}/robot1.py"
        },
        "match_status": status_str
    }

@app.post("/api/participant/matches/{match_id}/ready")
async def api_participant_ready(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    team_id = user["team_id"]
    match = get_match_by_id_or_code(conn, match_id)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    color = "blue" if match["blue_team_id"] == team_id else "yellow"
    sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = ?", (match["id"], team_id, color)).fetchone()
    if not sub or sub["status"] != "VALID":
        conn.close()
        return JSONResponse(status_code=400, content={"ok": False, "error": "INVALID_SUBMISSION", "message": "Valid upload required"})
        
    now = datetime.now().isoformat()
    set_ready_state(conn, match["id"], team_id, 1, now)
    update_match_status(conn, match["id"])
    
    updated_match = conn.execute("SELECT status FROM matches WHERE id = ?", (match["id"],)).fetchone()
    status_str = updated_match["status"] if updated_match else "WAITING_READY"
        
    conn.commit()
    conn.close()
    return {"ok": True, "match_status": status_str, "ready": True}

@app.post("/api/participant/matches/{match_id}/unready")
async def api_participant_unready(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    team_id = user["team_id"]
    match = get_match_by_id_or_code(conn, match_id)
    if not match or (match["blue_team_id"] != team_id and match["yellow_team_id"] != team_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    if match["status"] in ["RUNNING", "FINISHED"]:
        conn.close()
        return JSONResponse(status_code=400, content={"ok": False, "error": "LOCKED", "message": "Match is active"})
        
    now = datetime.now().isoformat()
    set_ready_state(conn, match["id"], team_id, 0, now)
    update_match_status(conn, match["id"])
    
    updated_match = conn.execute("SELECT status FROM matches WHERE id = ?", (match["id"],)).fetchone()
    status_str = updated_match["status"] if updated_match else "WAITING_READY"
    
    conn.commit()
    conn.close()
    return {"ok": True, "match_status": status_str, "ready": False}

@app.get("/api/participant/template/download")
async def api_download_template(user = Depends(get_current_user)):
    if not user or user["role"] != "peserta":
        raise HTTPException(status_code=403, detail="Unauthorized")
    zip_path = STATIC_DIR / "participant_template.zip"
    if not zip_path.exists():
        create_template_zip()
    return FileResponse(path=str(zip_path), filename="participant_template.zip", media_type="application/zip")

@app.get("/api/judge/matches")
async def api_judge_matches(user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    matches_raw = conn.execute("""
        SELECT m.*, 
               t_blue.name as blue_name, 
               t_yellow.name as yellow_name
        FROM matches m
        JOIN teams t_blue ON m.blue_team_id = t_blue.id
        JOIN teams t_yellow ON m.yellow_team_id = t_yellow.id
        ORDER BY m.id DESC
    """).fetchall()
    
    result_list = []
    for m in matches_raw:
        blue_sub = conn.execute("SELECT status FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'blue'", (m["id"], m["blue_team_id"])).fetchone()
        b_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], m["blue_team_id"])).fetchone()
        blue_ready = b_ready_row["is_ready"] == 1 if b_ready_row else False
        
        yellow_sub = conn.execute("SELECT status FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'yellow'", (m["id"], m["yellow_team_id"])).fetchone()
        y_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (m["id"], m["yellow_team_id"])).fetchone()
        yellow_ready = y_ready_row["is_ready"] == 1 if y_ready_row else False
        
        result_list.append({
            "id": m["id"],
            "code": m["code"],
            "blue_team": m["blue_name"],
            "yellow_team": m["yellow_name"],
            "status": m["status"],
            "blue_upload": blue_sub["status"] if blue_sub else None,
            "yellow_upload": yellow_sub["status"] if yellow_sub else None,
            "blue_ready": blue_ready,
            "yellow_ready": yellow_ready,
            "blue_score": m["blue_score"],
            "yellow_score": m["yellow_score"]
        })
    conn.close()
    return result_list

@app.get("/api/judge/matches/{match_id}")
async def api_judge_match_detail(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    blue_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'blue'", (match["id"], match["blue_team_id"])).fetchone()
    b_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], match["blue_team_id"])).fetchone()
    blue_ready = b_ready_row["is_ready"] == 1 if b_ready_row else False
    
    yellow_sub = conn.execute("SELECT * FROM submissions WHERE match_id = ? AND team_id = ? AND color = 'yellow'", (match["id"], match["yellow_team_id"])).fetchone()
    y_ready_row = conn.execute("SELECT is_ready FROM ready_states WHERE match_id = ? AND team_id = ? ORDER BY id DESC", (match["id"], match["yellow_team_id"])).fetchone()
    yellow_ready = y_ready_row["is_ready"] == 1 if y_ready_row else False
    
    conn.close()
    return {
        "id": match["id"],
        "code": match["code"],
        "status": match["status"],
        "blue": {
            "team_id": match["blue_team_id"],
            "team_name": match["blue_name"],
            "upload_status": blue_sub["status"] if blue_sub else None,
            "ready": blue_ready,
            "file_path": blue_sub["file_path"] if blue_sub else None
        },
        "yellow": {
            "team_id": match["yellow_team_id"],
            "team_name": match["yellow_name"],
            "upload_status": yellow_sub["status"] if yellow_sub else None,
            "ready": yellow_ready,
            "file_path": yellow_sub["file_path"] if yellow_sub else None
        },
        "stream_url": match["stream_url"],
        "score": {
            "blue": match["blue_score"],
            "yellow": match["yellow_score"]
        }
    }

@app.post("/api/judge/matches/{match_id}/start")
async def api_judge_start(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    # Ubah status ke PREPARING
    conn.execute("UPDATE matches SET status = 'PREPARING' WHERE id = ?", (match["id"],))
    conn.commit()
        
    match_info = {
        "match_id": match["code"],
        "blue": {
            "team_id": match["blue_team_id"],
            "team_name": match["blue_name"],
            "controller_path": "controllers/rcj_soccer_team_blue/robot1.py"
        },
        "yellow": {
            "team_id": match["yellow_team_id"],
            "team_name": match["yellow_name"],
            "controller_path": "controllers/rcj_soccer_team_yellow/robot1.py"
        },
        "duration_seconds": 20,
        "status": "READY_TO_RUN"
    }
    
    with open(RUNTIME_DIR / "current_match.json", "w") as f:
        json.dump(match_info, f, indent=2)
        
    prepare_cmd = ["python3", str(ROOT_DIR / "scripts" / "competition_prepare_match.py"), match["code"]]
    prep_res = subprocess.run(prepare_cmd, capture_output=True, text=True)
    if prep_res.returncode != 0:
        conn.close()
        return JSONResponse(status_code=500, content={"ok": False, "error": "PREPARE_FAILED", "message": prep_res.stderr})
        
    run_script = str(ROOT_DIR / "scripts" / "competition_run_match.py")
    subprocess.Popen(["python3", run_script])
    
    now = datetime.now().isoformat()
    conn.execute("UPDATE matches SET status = 'READY_TO_RUN', started_at = ? WHERE id = ?", (now, match["id"]))
    conn.commit()
    conn.close()
    
    return {
        "ok": True,
        "match_id": match["id"],
        "status": "READY_TO_RUN",
        "message": "Match sudah disiapkan. Jalankan Webots world soccer_1v1.wbt di komputer juri."
    }

@app.post("/api/judge/matches/{match_id}/reset")
async def api_judge_reset(match_id: str, data: Optional[ResetRequest] = None, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    mode = data.mode if data else "soft"
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    reset_cmd = ["python3", str(ROOT_DIR / "scripts" / "competition_reset_match.py")]
    subprocess.run(reset_cmd, capture_output=True)
    
    res_dir = RESULTS_DIR / match["code"]
    if res_dir.exists():
        shutil.rmtree(res_dir)
        
    if mode == "hard":
        conn.execute("DELETE FROM submissions WHERE match_id = ?", (match["id"],))
        conn.execute("UPDATE ready_states SET is_ready = 0 WHERE match_id = ?", (match["id"],))
        shutil.rmtree(UPLOADS_DIR / match["code"], ignore_errors=True)
        conn.execute("UPDATE matches SET status = 'WAITING_UPLOAD', blue_score = 0, yellow_score = 0, winner_team_id = NULL, started_at = NULL, finished_at = NULL WHERE id = ?", (match["id"],))
        updated_status = "WAITING_UPLOAD"
    else:
        conn.execute("UPDATE matches SET blue_score = 0, yellow_score = 0, winner_team_id = NULL, started_at = NULL, finished_at = NULL WHERE id = ?", (match["id"],))
        update_match_status(conn, match["id"], force=True)
        updated_match = conn.execute("SELECT status FROM matches WHERE id = ?", (match["id"],)).fetchone()
        updated_status = updated_match["status"] if updated_match else "WAITING_READY"
        
    conn.commit()
    conn.close()
    return {"ok": True, "status": updated_status, "message": f"Match reset (mode: {mode})."}

@app.post("/api/judge/matches/{match_id}/mark-running")
async def api_judge_mark_running(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    now = datetime.now().isoformat()
    conn.execute("UPDATE matches SET status = 'RUNNING', started_at = ? WHERE id = ?", (now, match["id"]))
    conn.commit()
    conn.close()
    return {"ok": True, "status": "RUNNING"}

@app.post("/api/judge/matches/{match_id}/mark-failed")
async def api_judge_mark_failed(match_id: str, data: MarkFailedRequest, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
    conn.execute("UPDATE matches SET status = 'FAILED' WHERE id = ?", (match["id"],))
    conn.commit()
    conn.close()
    return {"ok": True, "status": "FAILED"}

@app.post("/api/judge/matches/{match_id}/stream-url")
async def api_judge_stream_url(match_id: str, data: StreamUrlRequest, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
    conn.execute("UPDATE matches SET stream_url = ? WHERE id = ?", (data.stream_url, match["id"]))
    conn.commit()
    conn.close()
    return {"ok": True, "stream_url": data.stream_url}

# GENERAL PUBLIC MATCH APIS
@app.get("/api/matches/{match_id}/live-state")
async def api_get_live_state(match_id: str):
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    match_code = match["code"]
    
    result_path = RESULTS_DIR / match_code / "result.json"
    if result_path.exists():
        try:
            with open(result_path, "r") as f:
                res_data = json.load(f)
            conn = get_db_connection()
            m = conn.execute("SELECT * FROM matches WHERE code = ?", (match_code,)).fetchone()
            if m and m["status"] == "RUNNING":
                blue_score = res_data.get("blue_score", 0)
                yellow_score = res_data.get("yellow_score", 0)
                winner_name = res_data.get("winner", "TIE")
                
                winner_team_id = None
                if winner_name == res_data.get("blue_team"):
                    winner_team_id = m["blue_team_id"]
                elif winner_name == res_data.get("yellow_team"):
                    winner_team_id = m["yellow_team_id"]
                    
                now = datetime.now().isoformat()
                conn.execute("""
                    UPDATE matches 
                    SET status = 'FINISHED', blue_score = ?, yellow_score = ?, winner_team_id = ?, finished_at = ?
                    WHERE id = ?
                """, (blue_score, yellow_score, winner_team_id, now, m["id"]))
                conn.commit()
            conn.close()
            
            return {
                "match_id": match["id"],
                "match_code": match_code,
                "status": "FINISHED",
                "blue_team": match["blue_name"],
                "yellow_team": match["yellow_name"],
                "blue_score": res_data.get("blue_score", 0),
                "yellow_score": res_data.get("yellow_score", 0),
                "elapsed_seconds": res_data.get("duration_seconds", 20),
                "remaining_seconds": 0.0,
                "last_event": "MATCH_FINISH"
            }
        except Exception:
            pass
            
    live_state_path = RUNTIME_DIR / "live_state.json"
    if live_state_path.exists():
        try:
            with open(live_state_path, "r") as f:
                state_data = json.load(f)
            if state_data.get("match_id") == match_code:
                conn = get_db_connection()
                m = conn.execute("SELECT * FROM matches WHERE code = ?", (match_code,)).fetchone()
                if m and m["status"] in ["PREPARING", "READY_TO_RUN"] and state_data.get("status") == "RUNNING":
                    conn.execute("UPDATE matches SET status = 'RUNNING' WHERE id = ?", (m["id"],))
                    conn.commit()
                conn.close()
                return {
                    "match_id": match["id"],
                    "match_code": match_code,
                    "status": "RUNNING",
                    "blue_team": match["blue_name"],
                    "yellow_team": match["yellow_name"],
                    "blue_score": state_data.get("blue_score", 0),
                    "yellow_score": state_data.get("yellow_score", 0),
                    "elapsed_seconds": state_data.get("elapsed_seconds", 0.0),
                    "remaining_seconds": state_data.get("remaining_seconds", 20.0),
                    "last_event": state_data.get("last_event", "NONE")
                }
        except Exception:
            pass
            
    return {
        "match_id": match["id"],
        "match_code": match_code,
        "status": match["status"],
        "blue_team": match["blue_name"],
        "yellow_team": match["yellow_name"],
        "blue_score": 0,
        "yellow_score": 0,
        "elapsed_seconds": 0.0,
        "remaining_seconds": 20.0,
        "last_event": "NONE"
    }

@app.get("/api/matches/{match_id}/result")
async def api_get_result(match_id: str):
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    winner_color = None
    winner_team_name = None
    if match["status"] == "FINISHED":
        if match["winner_team_id"] == match["blue_team_id"]:
            winner_color = "blue"
            winner_team_name = match["blue_name"]
        elif match["winner_team_id"] == match["yellow_team_id"]:
            winner_color = "yellow"
            winner_team_name = match["yellow_name"]
            
    return {
        "match_id": match["id"],
        "match_code": match["code"],
        "status": match["status"],
        "blue_team": match["blue_name"],
        "yellow_team": match["yellow_name"],
        "blue_score": match["blue_score"],
        "yellow_score": match["yellow_score"],
        "winner_color": winner_color,
        "winner_team_name": winner_team_name
    }

@app.get("/api/matches/{match_id}/events")
async def api_get_events(match_id: str):
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    events_file = RESULTS_DIR / match["code"] / "events.jsonl"
    events = []
    if events_file.exists():
        try:
            with open(events_file, "r") as f:
                for line in f:
                    if line.strip():
                        events.append(json.loads(line))
        except Exception:
            pass
    return events

@app.get("/api/matches/{match_id}/watch")
async def api_watch_match(match_id: str):
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return {
        "match_id": match["id"],
        "code": match["code"],
        "blue_team": match["blue_name"],
        "yellow_team": match["yellow_name"],
        "status": match["status"],
        "stream_url": match["stream_url"],
        "live_state_url": f"/api/matches/{match['id']}/live-state",
        "events_url": f"/api/matches/{match['id']}/events"
    }

@app.post("/api/webots/matches/{match_id}/sync-result")
async def api_webots_sync_result(match_id: str):
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    result_path = RESULTS_DIR / match["code"] / "result.json"
    if not result_path.exists():
        raise HTTPException(status_code=400, detail="Result file not found yet")
        
    with open(result_path, "r") as f:
        res_data = json.load(f)
        
    conn = get_db_connection()
    blue_score = res_data.get("blue_score", 0)
    yellow_score = res_data.get("yellow_score", 0)
    winner_name = res_data.get("winner", "TIE")
    
    winner_team_id = None
    if winner_name == res_data.get("blue_team"):
        winner_team_id = match["blue_team_id"]
    elif winner_name == res_data.get("yellow_team"):
        winner_team_id = match["yellow_team_id"]
        
    now = datetime.now().isoformat()
    conn.execute("""
        UPDATE matches 
        SET status = 'FINISHED', blue_score = ?, yellow_score = ?, winner_team_id = ?, finished_at = ?
        WHERE id = ?
    """, (blue_score, yellow_score, winner_team_id, now, match["id"]))
    conn.commit()
    conn.close()
    
    return {
        "ok": True,
        "match_status": "FINISHED",
        "blue_score": blue_score,
        "yellow_score": yellow_score,
        "winner_team_id": winner_team_id
    }

@app.post("/api/webots/matches/{match_id}/prepare")
async def api_webots_prepare(match_id: str, user = Depends(get_current_user)):
    if not user or user["role"] not in ["judge", "juri", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    if not match:
        conn.close()
        raise HTTPException(status_code=404, detail="Match not found")
        
    conn.execute("UPDATE matches SET status = 'PREPARING' WHERE id = ?", (match["id"],))
    conn.commit()
    
    match_info = {
        "match_id": match["code"],
        "blue": {
            "team_id": match["blue_team_id"],
            "team_name": match["blue_name"],
            "controller_path": "controllers/rcj_soccer_team_blue/robot1.py"
        },
        "yellow": {
            "team_id": match["yellow_team_id"],
            "team_name": match["yellow_name"],
            "controller_path": "controllers/rcj_soccer_team_yellow/robot1.py"
        },
        "duration_seconds": 20,
        "status": "READY_TO_RUN"
    }
    
    with open(RUNTIME_DIR / "current_match.json", "w") as f:
        json.dump(match_info, f, indent=2)
        
    prepare_cmd = ["python3", str(ROOT_DIR / "scripts" / "competition_prepare_match.py"), match["code"]]
    prep_res = subprocess.run(prepare_cmd, capture_output=True, text=True)
    if prep_res.returncode != 0:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Prepare script failed: {prep_res.stderr}")
        
    conn.execute("UPDATE matches SET status = 'READY_TO_RUN' WHERE id = ?", (match["id"],))
    conn.commit()
    conn.close()
    
    return {
        "ok": True,
        "current_match_path": "web/runtime/current_match.json",
        "blue_controller": "controllers/rcj_soccer_team_blue/robot1.py",
        "yellow_controller": "controllers/rcj_soccer_team_yellow/robot1.py"
    }

@app.get("/api/webots/runtime")
async def api_webots_runtime():
    curr_exists = (RUNTIME_DIR / "current_match.json").exists()
    live_exists = (RUNTIME_DIR / "live_state.json").exists()
    
    current_match_data = None
    if curr_exists:
        try:
            with open(RUNTIME_DIR / "current_match.json", "r") as f:
                current_match_data = json.load(f)
        except Exception:
            pass
            
    live_state_data = None
    if live_exists:
        try:
            with open(RUNTIME_DIR / "live_state.json", "r") as f:
                live_state_data = json.load(f)
        except Exception:
            pass
            
    return {
        "current_match_exists": curr_exists,
        "live_state_exists": live_exists,
        "current_match": current_match_data,
        "live_state": live_state_data
    }

@app.post("/api/dev/matches/{match_id}/fake-live-state")
async def api_dev_fake_live_state(match_id: str, data: FakeLiveStateRequest):
    if os.environ.get("APP_ENV", "development") != "development":
        raise HTTPException(status_code=403, detail="Development endpoints are disabled")
        
    conn = get_db_connection()
    match = get_match_by_id_or_code(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    state_info = {
        "match_id": match["code"],
        "status": data.status,
        "blue_team": "Alpha",
        "yellow_team": "Beta",
        "blue_score": data.blue_score,
        "yellow_score": data.yellow_score,
        "elapsed_seconds": data.elapsed_seconds,
        "remaining_seconds": data.remaining_seconds,
        "last_event": data.last_event,
        "updated_at": datetime.now().isoformat()
    }
    
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    with open(RUNTIME_DIR / "live_state.json", "w") as f:
        json.dump(state_info, f, indent=2)
        
    return {"ok": True, "message": "Fake live state written"}

@app.post("/api/dev/matches/{match_id}/fake-result")
async def api_dev_fake_result(match_id: str, data: FakeResultRequest):
    if os.environ.get("APP_ENV", "development") != "development":
        raise HTTPException(status_code=403, detail="Development endpoints are disabled")
        
    conn = get_db_connection()
    match = get_match_with_teams(conn, match_id)
    conn.close()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
        
    winner_name = "TIE"
    if data.winner_color == "blue":
        winner_name = match["blue_name"]
    elif data.winner_color == "yellow":
        winner_name = match["yellow_name"]
        
    result_info = {
        "match_id": match["code"],
        "blue_team": match["blue_name"],
        "yellow_team": match["yellow_name"],
        "blue_score": data.blue_score,
        "yellow_score": data.yellow_score,
        "winner": winner_name,
        "status": "FINISHED",
        "duration_seconds": 20,
        "finished_at": datetime.now().isoformat()
    }
    
    match_result_dir = RESULTS_DIR / match["code"]
    match_result_dir.mkdir(parents=True, exist_ok=True)
    with open(match_result_dir / "result.json", "w") as f:
        json.dump(result_info, f, indent=2)
        
    return {"ok": True, "message": "Fake result written"}

import os
import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime

WEB_DIR = Path(__file__).resolve().parents[1]
DB_DIR = WEB_DIR / "data"
DB_PATH = DB_DIR / "competition.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pass(pwd: str) -> str:
    return hashlib.sha256(pwd.encode('utf-8')).hexdigest()

def seed_db():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Re-create tables if they don't exist
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        team_id INTEGER,
        created_at TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        institution TEXT,
        created_at TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        blue_team_id INTEGER NOT NULL,
        yellow_team_id INTEGER NOT NULL,
        status TEXT NOT NULL,
        blue_score INTEGER DEFAULT 0,
        yellow_score INTEGER DEFAULT 0,
        winner_team_id INTEGER,
        stream_url TEXT,
        scheduled_at TEXT,
        started_at TEXT,
        finished_at TEXT,
        created_at TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        team_id INTEGER NOT NULL,
        color TEXT NOT NULL,
        file_path TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        status TEXT NOT NULL,
        validation_message TEXT,
        uploaded_at TEXT NOT NULL
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ready_states (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        team_id INTEGER NOT NULL,
        is_ready INTEGER DEFAULT 0,
        ready_at TEXT
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS match_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        time_seconds REAL,
        event_type TEXT NOT NULL,
        payload_json TEXT,
        created_at TEXT NOT NULL
    );
    """)
    
    # Clear existing data for a clean seed
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM teams")
    cursor.execute("DELETE FROM matches")
    cursor.execute("DELETE FROM submissions")
    cursor.execute("DELETE FROM ready_states")
    cursor.execute("DELETE FROM match_events")
    
    now = datetime.now().isoformat()
    
    # 1. Create teams
    cursor.execute("INSERT INTO teams (id, name, institution, created_at) VALUES (1, ?, ?, ?)", ("Alpha", "Sekolah A", now))
    cursor.execute("INSERT INTO teams (id, name, institution, created_at) VALUES (2, ?, ?, ?)", ("Beta", "Sekolah B", now))
    
    # 2. Create users
    cursor.execute("""
    INSERT INTO users (id, name, email, password_hash, role, team_id, created_at)
    VALUES (1, ?, ?, ?, ?, ?, ?)
    """, ("Admin Demo", "admin@local.test", hash_pass("admin123"), "admin", None, now))
    
    cursor.execute("""
    INSERT INTO users (id, name, email, password_hash, role, team_id, created_at)
    VALUES (2, ?, ?, ?, ?, ?, ?)
    """, ("Juri Demo", "juri@local.test", hash_pass("juri123"), "juri", None, now))
    
    cursor.execute("""
    INSERT INTO users (id, name, email, password_hash, role, team_id, created_at)
    VALUES (3, ?, ?, ?, ?, ?, ?)
    """, ("Alpha Player", "alpha@local.test", hash_pass("alpha123"), "peserta", 1, now))
    
    cursor.execute("""
    INSERT INTO users (id, name, email, password_hash, role, team_id, created_at)
    VALUES (4, ?, ?, ?, ?, ?, ?)
    """, ("Beta Player", "beta@local.test", hash_pass("beta123"), "peserta", 2, now))
    
    # 3. Create initial MATCH-001
    cursor.execute("""
    INSERT INTO matches (id, code, blue_team_id, yellow_team_id, status, scheduled_at, created_at)
    VALUES (1, ?, ?, ?, ?, ?, ?)
    """, ("MATCH-001", 1, 2, "WAITING_UPLOAD", now, now))
    
    conn.commit()
    conn.close()
    
    print("Created admin@local.test / admin123")
    print("Created juri@local.test / juri123")
    print("Created alpha@local.test / alpha123")
    print("Created beta@local.test / beta123")
    print("Created MATCH-001 Alpha vs Beta")

if __name__ == "__main__":
    seed_db()

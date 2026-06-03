import sys
import json
import shutil
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).resolve().parents[1]
CONTROLLERS_DIR = ROOT_DIR / "controllers"
WEB_DIR = ROOT_DIR / "web"
RUNTIME_DIR = WEB_DIR / "runtime"
BACKUPS_DIR = WEB_DIR / "backups" / "controllers"
UPLOADS_DIR = WEB_DIR / "uploads"

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 competition_prepare_match.py <match_id>")
        sys.exit(1)
        
    match_id = sys.argv[1]
    
    current_match_file = RUNTIME_DIR / "current_match.json"
    if not current_match_file.exists():
        print(f"Error: {current_match_file} not found")
        sys.exit(1)
        
    with open(current_match_file, "r") as f:
        match_data = json.load(f)

    # Paths to source upload files
    blue_upload = UPLOADS_DIR / match_id / "blue" / "robot1.py"
    yellow_upload = UPLOADS_DIR / match_id / "yellow" / "robot1.py"
    
    # Paths to official destination files
    blue_dest = CONTROLLERS_DIR / "rcj_soccer_team_blue" / "robot1.py"
    yellow_dest = CONTROLLERS_DIR / "rcj_soccer_team_yellow" / "robot1.py"
    
    # Ensure backups exist
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    blue_backup = BACKUPS_DIR / "blue_robot1_original.py"
    yellow_backup = BACKUPS_DIR / "yellow_robot1_original.py"
    
    if not blue_backup.exists() and blue_dest.exists():
        shutil.copy2(blue_dest, blue_backup)
        print("Created original backup for blue robot1.py")
        
    if not yellow_backup.exists() and yellow_dest.exists():
        shutil.copy2(yellow_dest, yellow_backup)
        print("Created original backup for yellow robot1.py")

    # Copy blue submission
    if blue_upload.exists():
        shutil.copy2(blue_upload, blue_dest)
        print(f"Copied Blue team upload to {blue_dest}")
    else:
        print(f"Warning: Blue upload not found at {blue_upload}, using current/original controller.")
        
    # Copy yellow submission
    if yellow_upload.exists():
        shutil.copy2(yellow_upload, yellow_dest)
        print(f"Copied Yellow team upload to {yellow_dest}")
    else:
        print(f"Warning: Yellow upload not found at {yellow_upload}, using current/original controller.")

    # Clean old runtime states
    live_state_file = RUNTIME_DIR / "live_state.json"
    if live_state_file.exists():
        live_state_file.unlink()
        print("Cleaned up old live_state.json")
        
    print(f"Match preparation completed for {match_id}!")

if __name__ == "__main__":
    main()

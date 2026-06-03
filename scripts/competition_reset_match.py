import sys
import shutil
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).resolve().parents[1]
CONTROLLERS_DIR = ROOT_DIR / "controllers"
WEB_DIR = ROOT_DIR / "web"
RUNTIME_DIR = WEB_DIR / "runtime"
BACKUPS_DIR = WEB_DIR / "backups" / "controllers"

def main():
    print("Resetting match controllers and runtime...")
    
    # Terminate any running Webots processes
    import subprocess
    print("Terminating any running Webots processes...")
    try:
        subprocess.run(["pkill", "-9", "-f", "webots"], capture_output=True)
        subprocess.run(["pkill", "-9", "-f", "Webots"], capture_output=True)
    except Exception as e:
        print(f"Error terminating Webots: {e}")
    
    # Destination paths
    blue_dest = CONTROLLERS_DIR / "rcj_soccer_team_blue" / "robot1.py"
    yellow_dest = CONTROLLERS_DIR / "rcj_soccer_team_yellow" / "robot1.py"
    
    # Backup paths
    blue_backup = BACKUPS_DIR / "blue_robot1_original.py"
    yellow_backup = BACKUPS_DIR / "yellow_robot1_original.py"
    
    # Restore blue
    if blue_backup.exists():
        shutil.copy2(blue_backup, blue_dest)
        print("Restored original blue robot1.py")
    else:
        print("Warning: No original blue backup found to restore.")
        
    # Restore yellow
    if yellow_backup.exists():
        shutil.copy2(yellow_backup, yellow_dest)
        print("Restored original yellow robot1.py")
    else:
        print("Warning: No original yellow backup found to restore.")
        
    # Clean runtime files
    for file_name in ["current_match.json", "live_state.json"]:
        file_path = RUNTIME_DIR / file_name
        if file_path.exists():
            file_path.unlink()
            print(f"Removed runtime file: {file_name}")
            
    print("Reset completed successfully.")

if __name__ == "__main__":
    main()

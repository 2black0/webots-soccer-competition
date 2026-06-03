import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

def main():
    print("Launching Webots simulation in automatic mode...")
    
    # Environment variables
    env = os.environ.copy()
    env["RCJ_SIM_AUTO_MODE"] = "true"
    env["RCJ_SIM_1V1"] = "true"
    
    # Path to the world file
    world_path = str(ROOT_DIR / "worlds" / "soccer_1v1.wbt")
    
    cmd = [
        "webots",
        "--stdout",
        "--stderr",
        "--mode=realtime",
        world_path
    ]
    
    print(f"Running command: {' '.join(cmd)}")
    
    try:
        process = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        
        print("Webots completed.")
        if process.returncode != 0:
            print(f"Webots exited with code: {process.returncode}")
            if stderr:
                print(f"Stderr: {stderr}")
        else:
            print("Webots simulation executed successfully.")
            
    except Exception as e:
        print(f"Error running Webots: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

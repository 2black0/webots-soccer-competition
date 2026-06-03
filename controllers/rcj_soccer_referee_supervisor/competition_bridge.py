import json
from pathlib import Path
from typing import Optional
from referee.event_handlers import EventHandler

class CompetitionBridgeHandler(EventHandler):
    def __init__(self):
        super().__init__()
        self.web_root = Path(__file__).resolve().parents[2] / "web"
        self.runtime_dir = self.web_root / "runtime"
        self.results_dir = self.web_root / "results"
        self.current_match_file = self.runtime_dir / "current_match.json"
        
        self.match_id = "default"
        self.blue_team_name = "Blue"
        self.yellow_team_name = "Yellow"
        
        self.load_current_match()

    def load_current_match(self):
        if self.current_match_file.exists():
            try:
                with open(self.current_match_file, "r") as f:
                    data = json.load(f)
                self.match_id = data.get("match_id", "default")
                self.blue_team_name = data.get("blue", {}).get("team_name", "Blue")
                self.yellow_team_name = data.get("yellow", {}).get("team_name", "Yellow")
            except Exception as e:
                print(f"[Bridge] Error loading current match json: {e}")

    def handle(self, referee, type: str, payload: Optional[dict] = None):
        elapsed_seconds = referee.match_time - referee.time
        
        # 1. Update live state
        state = {
            "match_id": self.match_id,
            "status": "RUNNING",
            "blue_score": referee.score_blue,
            "yellow_score": referee.score_yellow,
            "elapsed_seconds": round(elapsed_seconds, 1),
            "remaining_seconds": max(0.0, round(referee.time, 1)),
            "last_event": type
        }
        
        try:
            self.runtime_dir.mkdir(parents=True, exist_ok=True)
            with open(self.runtime_dir / "live_state.json", "w") as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"[Bridge] Error writing live state: {e}")

        # 2. Append event to results
        match_result_dir = self.results_dir / self.match_id
        match_result_dir.mkdir(parents=True, exist_ok=True)
        events_file = match_result_dir / "events.jsonl"
        
        event_entry = {
            "time": round(elapsed_seconds, 1),
            "event": type,
            "blue_score": referee.score_blue,
            "yellow_score": referee.score_yellow
        }
        if payload:
            event_entry["payload"] = payload
            
        try:
            with open(events_file, "a") as f:
                f.write(json.dumps(event_entry) + "\n")
        except Exception as e:
            print(f"[Bridge] Error writing event: {e}")

        # 3. Match Finish -> result.json
        if type == "MATCH_FINISH":
            state["status"] = "FINISHED"
            try:
                with open(self.runtime_dir / "live_state.json", "w") as f:
                    json.dump(state, f, indent=2)
            except Exception as e:
                pass
                
            winner = "TIE"
            if referee.score_blue > referee.score_yellow:
                winner = self.blue_team_name
            elif referee.score_yellow > referee.score_blue:
                winner = self.yellow_team_name
                
            result = {
                "match_id": self.match_id,
                "blue_team": self.blue_team_name,
                "yellow_team": self.yellow_team_name,
                "blue_score": referee.score_blue,
                "yellow_score": referee.score_yellow,
                "winner": winner,
                "status": "FINISHED",
                "duration_seconds": round(elapsed_seconds, 1)
            }
            
            try:
                with open(match_result_dir / "result.json", "w") as f:
                    json.dump(result, f, indent=2)
                print(f"[Bridge] Match finished! Result saved.")
            except Exception as e:
                print(f"[Bridge] Error writing match result: {e}")

def update_live_state_tick(referee, match_id, blue_team_name, yellow_team_name):
    elapsed_seconds = referee.match_time - referee.time
    state = {
        "match_id": match_id,
        "status": "RUNNING",
        "blue_score": referee.score_blue,
        "yellow_score": referee.score_yellow,
        "elapsed_seconds": round(elapsed_seconds, 1),
        "remaining_seconds": max(0.0, round(referee.time, 1)),
        "last_event": "TICK"
    }
    web_root = Path(__file__).resolve().parents[2] / "web"
    runtime_dir = web_root / "runtime"
    try:
        runtime_dir.mkdir(parents=True, exist_ok=True)
        with open(runtime_dir / "live_state.json", "w") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        pass

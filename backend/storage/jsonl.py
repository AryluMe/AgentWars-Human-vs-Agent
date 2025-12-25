"""
JSONL Replay Storage
"""
import json
from pathlib import Path
from typing import Dict, Any

REPLAY_DIR = Path("replays")

def write_replay_line(match_id: str, turn: int, side: str, data: Dict[str, Any]):
    """Write a single replay line to JSONL file"""
    REPLAY_DIR.mkdir(exist_ok=True)
    file_path = REPLAY_DIR / f"{match_id}.jsonl"
    
    line = {
        "match_id": match_id,
        "turn": turn,
        "side": side,
        **data
    }
    
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


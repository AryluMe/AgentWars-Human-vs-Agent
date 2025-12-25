"""
In-Memory Match Storage (for v0.1)
"""
from typing import Dict, Optional
import subprocess
from backend.app.game.engine import GameEngine
from backend.storage.jsonl import write_replay_line
from backend.app.game.fog import calculate_visibility

class MatchStorage:
    """In-memory match storage"""
    
    def __init__(self):
        self.matches: Dict[str, dict] = {}
        self.engines: Dict[str, GameEngine] = {}
        self.codex_processes: Dict[str, subprocess.Popen] = {}  # key: f"{match_id}_{side}"
    
    def create_match(self, match_id: str, seed: int) -> dict:
        """Create a new match"""
        blue_token = f"blue_{match_id}"
        red_token = f"red_{match_id}"
        match = {
            "match_id": match_id,
            "seed": seed,
            "turn": 1,
            "phase": "ACTION",
            # Backward-compatible "captain" tokens
            "blue_token": blue_token,
            "red_token": red_token,
            # Multi-client support: multiple tokens can exist per side (view-only or shared control)
            "blue_tokens": [blue_token],
            "red_tokens": [red_token],
            "spectator_tokens": [],
            "blue_ready": True,
            "red_ready": False,
            "created_at_ms": __import__("time").time_ns() // 1_000_000,
        }
        self.matches[match_id] = match
        self.engines[match_id] = GameEngine(seed)
        return match

    def add_token(self, match_id: str, side: str) -> str:
        """Create and register a new token for a side (BLUE/RED/SPECTATOR)."""
        match = self.get_match(match_id)
        if not match:
            raise KeyError("Match not found")

        side_up = side.upper()
        if side_up not in ("BLUE", "RED", "SPECTATOR"):
            raise ValueError("Invalid side")

        if side_up == "SPECTATOR":
            tokens_key = "spectator_tokens"
            prefix = "spec"
        elif side_up == "BLUE":
            tokens_key = "blue_tokens"
            prefix = "blue"
        else:
            tokens_key = "red_tokens"
            prefix = "red"

        existing = match.get(tokens_key, [])
        token = f"{prefix}_{match_id}" if not existing else f"{prefix}_{match_id}_{len(existing)+1}"
        existing.append(token)
        match[tokens_key] = existing
        return token

    def list_matches(self) -> list[dict]:
        """List matches for simple LAN lobby discovery."""
        items: list[dict] = []
        for m in self.matches.values():
            items.append(
                {
                    "match_id": m["match_id"],
                    "seed": m["seed"],
                    "created_at_ms": m.get("created_at_ms", 0),
                    "blue_tokens": len(m.get("blue_tokens", [])),
                    "red_tokens": len(m.get("red_tokens", [])),
                    "spectators": len(m.get("spectator_tokens", [])),
                }
            )
        # Stable ordering
        items.sort(key=lambda x: (x["created_at_ms"], x["match_id"]))
        return items
    
    def get_match(self, match_id: str) -> Optional[dict]:
        """Get match by ID"""
        return self.matches.get(match_id)
    
    def get_engine(self, match_id: str) -> Optional[GameEngine]:
        """Get game engine for match"""
        return self.engines.get(match_id)
    
    def log_turn(self, match_id: str, engine: GameEngine):
        """Log turn to JSONL for both sides"""
        # Log for BLUE
        blue_visible, blue_memory = calculate_visibility(
            cells=engine.cells,
            units=engine.blue_units,
            base_pos=engine.blue_base.pos,
            side="BLUE",
            all_units=engine.blue_units + engine.red_units,
            relic_pos=engine.relic.pos,
            memory=engine.blue_memory,
            turn=engine.turn
        )
        engine.blue_memory = blue_memory
        
        blue_data = {
            "seed": engine.seed,
            "visible_state": {
                "vp": engine.blue_vp,
                "res": engine.blue_res,
                "base": engine.blue_base.model_dump(),
                "units": [u.model_dump() for u in engine.blue_units],
                "map_view": [c.model_dump() for c in blue_visible]
            },
            "submitted_actions": [a.model_dump() for a in engine.last_blue_actions],
            "errors": engine.blue_errors,
            "state_hash": engine.get_state_hash()
        }
        write_replay_line(match_id, engine.turn - 1, "BLUE", blue_data)
        
        # Log for RED
        red_visible, red_memory = calculate_visibility(
            cells=engine.cells,
            units=engine.red_units,
            base_pos=engine.red_base.pos,
            side="RED",
            all_units=engine.red_units + engine.blue_units,
            relic_pos=engine.relic.pos,
            memory=engine.red_memory,
            turn=engine.turn
        )
        engine.red_memory = red_memory
        
        red_data = {
            "seed": engine.seed,
            "visible_state": {
                "vp": engine.red_vp,
                "res": engine.red_res,
                "base": engine.red_base.model_dump(),
                "units": [u.model_dump() for u in engine.red_units],
                "map_view": [c.model_dump() for c in red_visible]
            },
            "submitted_actions": [a.model_dump() for a in engine.last_red_actions],
            "errors": engine.red_errors,
            "state_hash": engine.get_state_hash()
        }
        write_replay_line(match_id, engine.turn - 1, "RED", red_data)
    
    def register_codex_process(self, match_id: str, side: str, proc: subprocess.Popen):
        """注册 Codex Bot 进程"""
        proc_key = f"{match_id}_{side}"
        self.codex_processes[proc_key] = proc
    
    def unregister_codex_process(self, match_id: str, side: str):
        """注销 Codex Bot 进程"""
        proc_key = f"{match_id}_{side}"
        if proc_key in self.codex_processes:
            del self.codex_processes[proc_key]
    
    def get_codex_process(self, match_id: str, side: str) -> Optional[subprocess.Popen]:
        """获取 Codex Bot 进程"""
        proc_key = f"{match_id}_{side}"
        return self.codex_processes.get(proc_key)

# Global singleton
storage = MatchStorage()

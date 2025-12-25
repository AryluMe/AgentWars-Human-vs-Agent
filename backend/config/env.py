"""
Lightweight environment loader.

- Reads key=value pairs from config/.env.local (preferred) then config/.env.
- Does not overwrite already-set environment variables.
- Keeps dependencies minimal (no python-dotenv).
"""
from pathlib import Path
import os


ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT_DIR / "config"
ENV_FILES = [".env.local", ".env"]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key and key not in os.environ:
            os.environ[key] = value


def load_env() -> None:
    for name in ENV_FILES:
        _load_env_file(CONFIG_DIR / name)

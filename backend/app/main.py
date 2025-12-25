"""
Shadow Relay Backend - Main Entry Point
"""
import os
import socket
import sys
import traceback

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import bot, match, replay
from backend.config import load_env

# Load env from config/.env.local or config/.env if present
load_env()

app = FastAPI(title="Shadow Relay", version="0.1.0")

# CORS for LAN access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(match.router)
app.include_router(bot.router)
app.include_router(replay.router)


@app.get("/")
async def root():
    return {"message": "Shadow Relay Backend v0.1.0"}


def check_port_available(host: str, port: int) -> bool:
    """Check if the given port is available on the host."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((host, port))
        sock.close()
        return result != 0
    except Exception as e:
        print(f"[WARN] Failed to check port availability: {host}:{port} ({e})", file=sys.stderr)
        return False


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "8000"))

    port_before = check_port_available(host, port)

    try:
        uvicorn.run(app, host=host, port=port)
    except OSError as e:
        port_after = check_port_available(host, port)
        print(
            f"[ERROR] Failed to start uvicorn on {host}:{port} ({type(e).__name__}: {e}; "
            f"before_free={port_before}, after_free={port_after})",
            file=sys.stderr,
        )
        raise
    except Exception as e:
        print(
            f"[ERROR] Unexpected error while starting uvicorn on {host}:{port}: "
            f"{type(e).__name__}: {e}\n{traceback.format_exc()}",
            file=sys.stderr,
        )
        raise

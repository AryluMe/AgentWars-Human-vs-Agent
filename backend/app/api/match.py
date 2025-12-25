"""
Match API: create/join rooms
"""
from fastapi import APIRouter, HTTPException
from typing import Literal, Optional
from backend.storage.in_memory import storage
from backend.app.api.codex_bridge import get_codex_bridge
import uuid
import time
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/match", tags=["match"])

@router.post("/create")
async def create_match(seed: int = None):
    """Create a new match room"""
    match_id = str(uuid.uuid4())[:8]
    if seed is None:
        seed = int(time.time() * 1000) % 1000000
    
    match = storage.create_match(match_id, seed)
    
    return {
        "match_id": match["match_id"],
        "seed": match["seed"],
        "blue_token": match["blue_token"]
    }

@router.post("/join")
async def join_match(match_id: str, side: str = "RED", new_token: bool = False):
    """Join an existing match (supports multi-client tokens)."""
    match = storage.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    side_up = side.upper()
    if side_up not in ("BLUE", "RED", "SPECTATOR"):
        raise HTTPException(status_code=400, detail="Invalid side")

    # Backward-compatible default: return the "captain" token unless explicitly requesting a new one.
    if side_up != "SPECTATOR" and not new_token:
        token = match["blue_token"] if side_up == "BLUE" else match["red_token"]
    else:
        token = storage.add_token(match_id, side_up)

    if side_up == "BLUE":
        match["blue_ready"] = True
        return {"blue_token": token}
    if side_up == "SPECTATOR":
        return {"spectator_token": token}
    match["red_ready"] = True
    return {"red_token": token}

@router.get("/list")
async def list_matches():
    """Simple LAN lobby discovery endpoint."""
    return {"matches": storage.list_matches()}

@router.post("/create_with_codex")
async def create_match_with_codex(
    seed: Optional[int] = None,
    codex_side: Literal["RED", "BLUE"] = "RED",
    auto_start: bool = True
):
    """
    创建对局并可选启动 Codex Bot
    
    Args:
        seed: 随机种子（可选）
        codex_side: Codex Bot 的阵营（RED/BLUE）
        auto_start: 是否自动启动 Codex Bot
    
    Returns:
        对局信息和人类玩家令牌
    """
    # 1. 创建对局
    match_id = str(uuid.uuid4())[:8]
    if seed is None:
        seed = int(time.time() * 1000) % 1000000
    
    match = storage.create_match(match_id, seed)
    
    # 2. 确定 token
    codex_side_up = codex_side.upper()
    if codex_side_up == "RED":
        codex_token = match["red_token"]
        human_token = match["blue_token"]
        human_side = "BLUE"
    else:
        codex_token = match["blue_token"]
        human_token = match["red_token"]
        human_side = "RED"
    
    # 3. 启动 Codex CLI（如果需要）
    codex_proc = None
    if auto_start:
        try:
            bridge = get_codex_bridge()
            codex_proc = bridge.start_codex_bot(
                match_id=match_id,
                side=codex_side_up,
                token=codex_token,
                base_url="http://localhost:8000"
            )
            
            # 注册进程到 storage
            storage.register_codex_process(match_id, codex_side_up, codex_proc)
            
            logger.info(f"✓ 对局已创建，Codex Bot 已启动: {match_id}, {codex_side_up}")
        except Exception as e:
            logger.error(f"启动 Codex Bot 失败: {e}", exc_info=True)
            return {
                "match_id": match_id,
                "seed": seed,
                "codex_side": codex_side_up,
                "human_side": human_side,
                "human_token": human_token,
                "codex_started": False,
                "error": str(e)
            }
    
    return {
        "match_id": match_id,
        "seed": seed,
        "codex_side": codex_side_up,
        "human_side": human_side,
        "human_token": human_token,
        "codex_started": auto_start,
        "codex_pid": codex_proc.pid if codex_proc else None
    }

@router.post("/stop_codex")
async def stop_codex_bot(match_id: str, side: str):
    """
    停止 Codex Bot 进程
    
    Args:
        match_id: 对局 ID
        side: 阵营 (BLUE/RED)
    
    Returns:
        操作结果
    """
    try:
        bridge = get_codex_bridge()
        success = bridge.stop_codex_bot(match_id, side.upper())
        
        if success:
            storage.unregister_codex_process(match_id, side.upper())
            return {"success": True, "message": f"Codex Bot 已停止: {match_id}_{side}"}
        else:
            return {"success": False, "message": "未找到对应的 Codex Bot 进程"}
    except Exception as e:
        logger.error(f"停止 Codex Bot 失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/codex_status")
async def get_codex_status(match_id: str, side: str):
    """
    获取 Codex Bot 进程状态
    
    Args:
        match_id: 对局 ID
        side: 阵营
    
    Returns:
        进程状态
    """
    bridge = get_codex_bridge()
    status = bridge.get_process_status(match_id, side.upper())
    return status

@router.get("/codex_list")
async def list_codex_processes():
    """列出所有 Codex Bot 进程"""
    bridge = get_codex_bridge()
    processes = bridge.list_all_processes()
    return {"processes": processes}

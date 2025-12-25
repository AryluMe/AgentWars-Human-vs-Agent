"""
Bot API: /api/state and /api/action
"""
from fastapi import APIRouter, HTTPException
from typing import List
from backend.storage.in_memory import storage
from backend.app.game.models import GameAction, GameStateResponse, PlayerState
from backend.app.game.fog import calculate_visibility

router = APIRouter(prefix="/api", tags=["bot"])

@router.get("/state")
async def get_state(match_id: str, side: str, token: str):
    """Get visible state for a side (Fog of War applied)"""
    match = storage.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    side_up = side.upper()
    if side_up not in ("BLUE", "RED"):
        raise HTTPException(status_code=400, detail="Invalid side")

    # Validate token (multi-client + spectator support)
    is_spectator = token in match.get("spectator_tokens", [])
    if not is_spectator:
        expected_list = match.get("blue_tokens", []) if side_up == "BLUE" else match.get("red_tokens", [])
        if token not in expected_list:
            raise HTTPException(status_code=403, detail="Invalid token")
    
    engine = storage.get_engine(match_id)
    if not engine:
        raise HTTPException(status_code=500, detail="Engine not found")
    
    # Get player-specific state
    if side_up == "BLUE":
        player_state = PlayerState(
            side="BLUE",
            vp=engine.blue_vp,
            res=engine.blue_res,
            base=engine.blue_base,
            units=engine.blue_units
        )
        errors = engine.blue_errors
        all_units = engine.blue_units + engine.red_units
    else:
        player_state = PlayerState(
            side="RED",
            vp=engine.red_vp,
            res=engine.red_res,
            base=engine.red_base,
            units=engine.red_units
        )
        errors = engine.red_errors
        all_units = engine.red_units + engine.blue_units
    
    # Apply Fog of War
    visible_cells, new_memory = calculate_visibility(
        cells=engine.cells,
        units=player_state.units,
        base_pos=player_state.base.pos,
        side=side_up,
        all_units=all_units,
        relic_pos=engine.relic.pos,
        memory=engine.blue_memory if side_up == "BLUE" else engine.red_memory,
        turn=engine.turn
    )
    if side_up == "BLUE":
        engine.blue_memory = new_memory
    else:
        engine.red_memory = new_memory

    relic_visible = any(cell.relic for cell in visible_cells)

    if side_up == "BLUE":
        self_submitted = engine.blue_submitted
        enemy_submitted = engine.red_submitted
    else:
        self_submitted = engine.red_submitted
        enemy_submitted = engine.blue_submitted

    match_ready = bool(match.get("blue_ready")) and bool(match.get("red_ready"))
    
    # Build response
    response = GameStateResponse(
        match_id=match_id,
        seed=engine.seed,
        turn=engine.turn,
        phase=engine.phase,
        time_left_ms=-1,  # No time limit (turn-based mode)
        self=player_state,
        map_view=visible_cells,
        public={
            "beacon": engine.beacon.model_dump(),
            "relic": {
                "cooldown": engine.relic.cooldown,
                "pos": engine.relic.pos.model_dump() if relic_visible and engine.relic.pos else None
            }
        },
        errors_since_last=errors,
        turn_state={
            "match_ready": match_ready,
            "self_submitted": self_submitted,
            "enemy_submitted": enemy_submitted,
        },
        history=engine.blue_logs if side_up == "BLUE" else engine.red_logs,
        state_hash=engine.get_state_hash()
    )
    
    return response

@router.get("/ai_status")
async def get_ai_status(match_id: str, side: str, token: str):
    """
    获取人工智能对手的状态（用于前端显示）
    
    Args:
        match_id: 对局 ID
        side: 当前玩家阵营
        token: 认证令牌
    
    Returns:
        AI状态信息
    """
    match = storage.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    side_up = side.upper()
    if side_up not in ("BLUE", "RED"):
        raise HTTPException(status_code=400, detail="Invalid side")
    
    # 验证token
    expected_list = match.get("blue_tokens", []) if side_up == "BLUE" else match.get("red_tokens", [])
    if token not in expected_list and token not in match.get("spectator_tokens", []):
        raise HTTPException(status_code=403, detail="Invalid token")
    
    engine = storage.get_engine(match_id)
    if not engine:
        raise HTTPException(status_code=500, detail="Engine not found")
    
    # 确定AI阵营（对手阵营）
    ai_side = "RED" if side_up == "BLUE" else "BLUE"
    
    # 检查AI是否已提交
    ai_submitted = engine.red_submitted if ai_side == "RED" else engine.blue_submitted
    
    # 检查AI进程是否在运行
    ai_running = False
    try:
        from backend.app.api.codex_bridge import get_codex_bridge
        bridge = get_codex_bridge()
        proc_status = bridge.get_process_status(match_id, ai_side)
        if proc_status and isinstance(proc_status, dict):
            ai_running = proc_status.get("running", False)
    except Exception:
        # 如果无法获取进程状态，忽略（AI可能未启动）
        pass
    
    # 确定AI状态
    if ai_submitted:
        status = "已提交"
        message = "人工智能已提交动作，等待回合结算"
    elif ai_running:
        status = "思考中"
        message = "人工智能正在分析局势并制定策略..."
    else:
        status = "等待中"
        message = "等待人工智能响应"
    
    return {
        "status": status,
        "message": message,
        "ai_side": ai_side,
        "ai_submitted": ai_submitted,
        "ai_running": ai_running
    }

@router.post("/action")
async def submit_action(match_id: str, side: str, token: str, actions: List[GameAction]):
    """Submit actions for current turn"""
    match = storage.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    side_up = side.upper()
    if side_up not in ("BLUE", "RED"):
        raise HTTPException(status_code=400, detail="Invalid side")

    # Spectators cannot submit actions
    if token in match.get("spectator_tokens", []):
        raise HTTPException(status_code=403, detail="Spectators cannot submit actions")

    # Validate token (multi-client support)
    expected_list = match.get("blue_tokens", []) if side_up == "BLUE" else match.get("red_tokens", [])
    if token not in expected_list:
        raise HTTPException(status_code=403, detail="Invalid token")
    
    engine = storage.get_engine(match_id)
    if not engine:
        raise HTTPException(status_code=500, detail="Engine not found")
    
    # Submit actions
    accepted, errors = engine.submit_actions(side_up, actions)
    
    # Check if both sides submitted, then resolve
    if engine.can_resolve():
        result = engine.apply_turn()
        # Write to JSONL (will implement later)
        storage.log_turn(match_id, engine)
    
    return {
        "accepted": accepted,
        "server_turn": engine.turn,
        "errors": errors
    }

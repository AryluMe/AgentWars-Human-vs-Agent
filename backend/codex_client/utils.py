"""
Utility functions for formatting game state and parsing responses
"""
from typing import List, Dict, Any
from backend.app.game.models import GameStateResponse, Cell, Unit, Pos


def format_units(units: List[Unit]) -> str:
    """格式化单位列表为易读文本"""
    if not units:
        return "无单位"
    
    lines = []
    for unit in units:
        carrying_str = "（携带圣物）" if unit.carrying else ""
        lines.append(
            f"- 单位 {unit.id} ({unit.type}): "
            f"HP {unit.hp}/{unit.maxHp}, "
            f"位置 ({unit.pos.x}, {unit.pos.y}){carrying_str}"
        )
    return "\n".join(lines)


def format_map_view(cells: List[Cell], focus_area: Dict[str, Any] = None) -> str:
    """
    格式化地图视图为易读文本
    focus_area: {"center": Pos, "radius": int} - 可选，聚焦特定区域
    """
    terrain_names = {
        0: "空地",
        1: "墙体",
        2: "资源",
        3: "基地",
        4: "信标",
        5: "圣物点"
    }
    
    vis_names = {
        0: "未知",
        1: "记忆",
        2: "可见"
    }
    
    # 按坐标分组
    cell_map = {(cell.x, cell.y): cell for cell in cells}
    
    # 确定显示范围
    if focus_area:
        center = focus_area["center"]
        radius = focus_area.get("radius", 3)
        x_range = range(max(0, center.x - radius), min(13, center.x + radius + 1))
        y_range = range(max(0, center.y - radius), min(13, center.y + radius + 1))
    else:
        x_range = range(13)
        y_range = range(13)
    
    lines = []
    lines.append("\n地图概况（关键位置）：")
    
    # 列出关键位置
    for pos, cell in cell_map.items():
        if cell.terrain in [2, 3, 4, 5]:  # 资源、基地、信标、圣物点
            info_parts = [f"({pos[0]}, {pos[1]}) - {terrain_names[cell.terrain]}"]
            if cell.vis == 2:  # 可见
                if cell.unit:
                    info_parts.append(f"有{cell.unit.side}方{cell.unit.type}")
                if cell.relic:
                    info_parts.append("有圣物")
                if cell.smoke:
                    info_parts.append("有烟雾")
                if cell.resourceAmount and cell.resourceAmount > 0:
                    info_parts.append(f"资源量{cell.resourceAmount}")
            else:
                info_parts.append(f"[{vis_names[cell.vis]}]")
            lines.append("  " + ", ".join(info_parts))
    
    # 列出可见敌方单位
    lines.append("\n可见敌方单位：")
    enemy_units = [cell for cell in cells if cell.unit and cell.vis == 2]
    if enemy_units:
        for cell in enemy_units:
            unit = cell.unit
            lines.append(
                f"  - {unit.side}方 {unit.type} (单位{unit.id}): "
                f"HP {unit.hp}/{unit.maxHp}, 位置 ({cell.x}, {cell.y})"
            )
    else:
        lines.append("  无")
    
    return "\n".join(lines)


def format_state_summary(state: GameStateResponse) -> str:
    """生成完整的状态摘要"""
    lines = [
        f"=== 回合 {state.turn} 战场状态 ===",
        f"我方阵营: {state.self.side}",
        f"我方 VP: {state.self.vp} / 100",
        f"敌方 VP: 未知（Fog）",
        f"我方资源: {state.self.res}",
        f"基地状态: HP {state.self.base.hp}/{state.self.base.maxHp}, 位置 ({state.self.base.pos.x}, {state.self.base.pos.y})",
        "",
        "我方单位:",
        format_units(state.self.units),
        "",
        "地图信息:",
        format_map_view(state.map_view),
        "",
        "公共信息:",
        f"  信标: 占领者 = {state.public['beacon']['owner'] or '无'}, 连续占领 = {state.public['beacon']['hold_streak']} 回合",
        f"  圣物: 冷却 = {state.public['relic']['cooldown']}, 位置 = {state.public['relic']['pos'] or '未知'}",
        "",
        f"回合状态: 己方已提交 = {state.turn_state.get('self_submitted', False)}, 敌方已提交 = {state.turn_state.get('enemy_submitted', False)}",
    ]
    
    if state.errors_since_last:
        lines.append("\n上回合错误:")
        for err in state.errors_since_last:
            lines.append(f"  - {err}")
    
    if state.history:
        lines.append("\n最近事件:")
        for msg in state.history[-5:]:  # 只显示最近 5 条
            lines.append(f"  - {msg}")
    
    return "\n".join(lines)


def validate_actions(actions: List[Dict[str, Any]]) -> tuple[bool, str]:
    """
    基本验证动作格式
    返回: (是否有效, 错误消息)
    """
    if not isinstance(actions, list):
        return False, "动作必须是列表"
    
    required_fields = {"type", "unitId"}
    action_with_target = {"MOVE", "ATTACK", "PING", "USE_SMOKE", "USE_REPAIR"}
    
    for i, action in enumerate(actions):
        if not isinstance(action, dict):
            return False, f"动作 {i} 必须是字典"
        
        missing = required_fields - set(action.keys())
        if missing:
            return False, f"动作 {i} 缺少字段: {missing}"
        
        action_type = action.get("type")
        if action_type in action_with_target and "target" not in action and "targetUnitId" not in action:
            return False, f"动作 {i} ({action_type}) 需要 target 或 targetUnitId"
        
        # 验证坐标范围
        if "target" in action:
            target = action["target"]
            if not isinstance(target, dict) or "x" not in target or "y" not in target:
                return False, f"动作 {i} 的 target 格式错误"
            if not (0 <= target["x"] <= 12 and 0 <= target["y"] <= 12):
                return False, f"动作 {i} 的 target 坐标超出范围"
    
    return True, ""


def calculate_manhattan_distance(pos1: Pos, pos2: Pos) -> int:
    """计算曼哈顿距离"""
    return abs(pos1.x - pos2.x) + abs(pos1.y - pos2.y)


def get_adjacent_positions(pos: Pos) -> List[Pos]:
    """获取相邻位置（曼哈顿距离=1）"""
    adjacent = []
    for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
        x, y = pos.x + dx, pos.y + dy
        if 0 <= x <= 12 and 0 <= y <= 12:
            adjacent.append(Pos(x=x, y=y))
    return adjacent


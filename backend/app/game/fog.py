"""
Fog of War - Visibility Calculation
"""
from typing import List, Dict, Tuple, Optional
from .models import Cell, Unit, Pos, FogStatus
import copy

GRID_SIZE = 13

def calculate_visibility(
    cells: List[Cell],
    units: List[Unit],
    base_pos: Pos,
    side: str,
    all_units: List[Unit],
    relic_pos: Pos = None,
    memory: Optional[Dict[Tuple[int, int], int]] = None,
    turn: Optional[int] = None
) -> Tuple[List[Cell], Dict[Tuple[int, int], int]]:
    """
    Calculate visible cells for a side (Fog clipping)
    Returns cells with vis updated: 0=unknown, 1=memory, 2=visible
    """
    if memory is None:
        memory = {}
    new_memory = dict(memory)

    # Deep copy to avoid mutation
    result = []
    for cell in cells:
        new_cell = cell.model_copy(deep=True)
        key = (new_cell.x, new_cell.y)
        if key in new_memory:
            new_cell.vis = FogStatus.MEMORY
            new_cell.last_seen_turn = new_memory[key]
        else:
            new_cell.vis = FogStatus.UNKNOWN
            new_cell.last_seen_turn = None

        # Clear units in memory/unknown (will be re-added if visible)
        new_cell.unit = None
        new_cell.relic = False
        
        result.append(new_cell)
    
    # Calculate vision sources
    vision_sources = [
        {"pos": base_pos, "range": 4}
    ]
    for unit in units:
        vision_range = 5 if unit.type == "Scout" else 3
        vision_sources.append({"pos": unit.pos, "range": vision_range})
    
    # Update visibility
    for src in vision_sources:
        for cell in result:
            if _dist(src["pos"], Pos(x=cell.x, y=cell.y)) <= src["range"]:
                cell.vis = FogStatus.VISIBLE
                if turn is not None:
                    cell.last_seen_turn = turn
                    new_memory[(cell.x, cell.y)] = turn
    
    # Add visible units and relic
    for cell in result:
        if cell.vis == FogStatus.VISIBLE:
            # Add units at this position
            for unit in all_units:
                if unit.pos.x == cell.x and unit.pos.y == cell.y:
                    cell.unit = unit
            
            # Add relic if present
            if relic_pos and relic_pos.x == cell.x and relic_pos.y == cell.y:
                cell.relic = True
    
    return result, new_memory

def _dist(p1: Pos, p2: Pos) -> int:
    """Manhattan distance"""
    return abs(p1.x - p2.x) + abs(p1.y - p2.y)


"""
Game Rules - Validation and Resolution Order
"""
from typing import List
from .models import GameAction

def validate_action(action: GameAction, game_state) -> tuple[bool, str]:
    """Validate a single action"""
    # TODO: Implement validation
    return True, ""

def resolve_turn(blue_actions: List[GameAction], red_actions: List[GameAction], game_state):
    """
    Resolve turn in deterministic order:
    1. Validate actions (illegal -> WAIT)
    2. MOVE (conflicts/swap)
    3. PICKUP/DROP/DELIVER (Relic)
    4. ATTACK (base included)
    5. GATHER (resources)
    6. Beacon scoring (streak>=2 -> +VP)
    7. Win condition check
    """
    # TODO: Implement
    pass


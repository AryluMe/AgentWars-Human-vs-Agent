"""
Deterministic Game Engine
"""
from typing import List, Dict, Optional, Tuple
from .models import (
    GameAction, Unit, Cell, Pos, Base, BeaconState, RelicState,
    TerrainType, FogStatus, ActionType
)
import hashlib
import json
import random

GRID_SIZE = 13
MAX_TURNS = 200
INITIAL_VP = 0
INITIAL_RES = 5
WIN_VP = 100

class GameEngine:
    """Deterministic game state machine"""
    
    def __init__(self, seed: int):
        self.seed = seed
        self.turn = 1
        self.phase = "ACTION"
        
        # Initialize map
        self.cells: List[Cell] = self._init_map()
        
        # Initialize players
        self.blue_vp = INITIAL_VP
        self.blue_res = INITIAL_RES
        self.blue_base = Base(hp=120, maxHp=120, pos=Pos(x=1, y=6))
        self.blue_units: List[Unit] = [
            Unit(id="1", type="Scout", hp=30, maxHp=30, pos=Pos(x=2, y=5), carrying=False, side="BLUE"),
            Unit(id="2", type="Raider", hp=50, maxHp=50, pos=Pos(x=2, y=7), carrying=False, side="BLUE")
        ]
        
        self.red_vp = INITIAL_VP
        self.red_res = INITIAL_RES
        self.red_base = Base(hp=120, maxHp=120, pos=Pos(x=11, y=6))
        self.red_units: List[Unit] = [
            Unit(id="1", type="Scout", hp=30, maxHp=30, pos=Pos(x=10, y=5), carrying=False, side="RED"),
            Unit(id="2", type="Raider", hp=50, maxHp=50, pos=Pos(x=10, y=7), carrying=False, side="RED")
        ]
        
        # Global objects
        self.beacon = BeaconState(hold_streak=0, owner=None)
        self.relic = RelicState(cooldown=0, pos=Pos(x=6, y=6))
        
        # Pending actions for current turn
        self.blue_actions: List[GameAction] = []
        self.red_actions: List[GameAction] = []
        self.last_blue_actions: List[GameAction] = []
        self.last_red_actions: List[GameAction] = []
        self.blue_submitted = False
        self.red_submitted = False
        
        # Error tracking
        self.blue_errors: List[dict] = []
        self.red_errors: List[dict] = []
        
        # Fog memory per side: {(x, y): last_seen_turn}
        self.blue_memory: Dict[Tuple[int, int], int] = {}
        self.red_memory: Dict[Tuple[int, int], int] = {}

        # Battle logs (messages since last turn)
        self.blue_logs: List[str] = ["游戏开始"]
        self.red_logs: List[str] = ["游戏开始"]
    
    def _init_map(self) -> List[Cell]:
        """Initialize map with deterministic random walls"""
        cells = []
        rng = random.Random(self.seed)
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                terrain = TerrainType.EMPTY
                
                # Special locations
                if x == 1 and y == 6:
                    terrain = TerrainType.BASE  # Blue base
                elif x == 11 and y == 6:
                    terrain = TerrainType.BASE  # Red base
                elif x == 6 and y == 6:
                    terrain = TerrainType.RELIC_SPAWN
                elif x == 6 and y == 2:
                    terrain = TerrainType.BEACON
                elif (x == 3 and y == 3) or (x == 9 and y == 9):
                    terrain = TerrainType.RESOURCE
                # Random walls (deterministic based on seed)
                elif rng.random() > 0.85:
                    terrain = TerrainType.WALL
                
                cells.append(Cell(
                    x=x, y=y,
                    terrain=terrain,
                    vis=FogStatus.UNKNOWN,
                    resourceAmount=100 if terrain == TerrainType.RESOURCE else 0
                ))
        
        return cells
    
    def submit_actions(self, side: str, actions: List[GameAction]) -> Tuple[bool, List[dict]]:
        """Submit actions for a side"""
        if side == "BLUE":
            if self.blue_submitted:
                return False, [{"code": "ALREADY_SUBMITTED", "msg": "Actions already submitted"}]
            self.blue_actions = actions
            self.blue_submitted = True
            return True, []
        elif side == "RED":
            if self.red_submitted:
                return False, [{"code": "ALREADY_SUBMITTED", "msg": "Actions already submitted"}]
            self.red_actions = actions
            self.red_submitted = True
            return True, []
        return False, [{"code": "INVALID_SIDE", "msg": "Invalid side"}]
    
    def can_resolve(self) -> bool:
        """Check if both sides submitted"""
        return self.blue_submitted and self.red_submitted
    
    def apply_turn(self) -> dict:
        """Apply turn with deterministic resolution order"""
        if not self.can_resolve():
            return {"error": "Not all sides submitted"}
        
        # Add separator for new turn
        turn_header = f"--- 第 {self.turn} 回合结算 ---"
        self._log("BLUE", turn_header)
        self._log("RED", turn_header)

        # Store actions for replay logging
        self.last_blue_actions = self.blue_actions.copy()
        self.last_red_actions = self.red_actions.copy()
        
        self.blue_errors = []
        self.red_errors = []
        
        # Preserve submitted actions for logging
        self.last_blue_actions = list(self.blue_actions)
        self.last_red_actions = list(self.red_actions)

        # Resolution order
        self._validate_actions()
        self._resolve_moves()
        self._resolve_pickups()
        self._resolve_attacks()
        self._remove_dead_units()
        self._resolve_gathers()
        self._resolve_beacon()
        self._resolve_relic_respawn()
        self._passive_income()
        
        # Advance turn
        self.turn += 1
        self.blue_submitted = False
        self.red_submitted = False
        self.blue_actions = []
        self.red_actions = []
        
        # Check win condition
        if self.turn > MAX_TURNS or self.blue_vp >= WIN_VP or self.red_vp >= WIN_VP or self.blue_base.hp <= 0 or self.red_base.hp <= 0:
            self.phase = "END"
            if self.blue_base.hp <= 0:
                self._log("RED", "敌方基地已被摧毁！我方获胜！")
                self._log("BLUE", "我方基地已被摧毁！游戏结束。")
            elif self.red_base.hp <= 0:
                self._log("BLUE", "敌方基地已被摧毁！我方获胜！")
                self._log("RED", "我方基地已被摧毁！游戏结束。")
        
        return {"turn": self.turn, "phase": self.phase}
    
    def _validate_actions(self):
        """Validate all actions (invalid -> WAIT)"""
        self.blue_actions = self._validate_actions_for_side(self.blue_actions, "BLUE")
        self.red_actions = self._validate_actions_for_side(self.red_actions, "RED")

    def _validate_actions_for_side(self, actions: List[GameAction], side: str) -> List[GameAction]:
        seen = set()
        validated: List[GameAction] = []
        for action in actions:
            if action.unitId in seen:
                self._add_error(side, "DUPLICATE_ACTION", "Multiple actions for same unit", action.unitId)
                validated.append(GameAction(type=ActionType.WAIT, unitId=action.unitId))
                continue
            seen.add(action.unitId)
            validated.append(self._validate_action(action, side))
        return validated
    
    def _validate_action(self, action: GameAction, side: str) -> GameAction:
        """Validate single action, return WAIT if invalid"""
        units = self.blue_units if side == "BLUE" else self.red_units
        unit = next((u for u in units if u.id == action.unitId), None)
        
        if not unit:
            self._add_error(side, "UNIT_NOT_FOUND", f"Unit {action.unitId} not found", action.unitId)
            return GameAction(type=ActionType.WAIT, unitId=action.unitId)
        if unit.hp <= 0:
            self._add_error(side, "UNIT_DEAD", "Unit is destroyed", action.unitId)
            return GameAction(type=ActionType.WAIT, unitId=action.unitId)

        if action.type not in {
            ActionType.MOVE, ActionType.ATTACK, ActionType.GATHER,
            ActionType.PICKUP, ActionType.DROP, ActionType.DELIVER,
            ActionType.PING, ActionType.USE_SMOKE, ActionType.USE_REPAIR,
            ActionType.WAIT
        }:
            self._add_error(side, "INVALID_ACTION", "Unknown action type", action.unitId)
            return GameAction(type=ActionType.WAIT, unitId=action.unitId)

        if action.target:
            if not self._in_bounds(action.target.x, action.target.y):
                self._add_error(side, "OUT_OF_BOUNDS", "Target out of bounds", action.unitId)
                return GameAction(type=ActionType.WAIT, unitId=action.unitId)
        
        if action.type == ActionType.MOVE:
            if not action.target or self._dist(unit.pos, action.target) != 1:
                self._add_error(side, "INVALID_MOVE", "Move distance must be 1", action.unitId)
                return GameAction(type=ActionType.WAIT, unitId=action.unitId)
            
            cell = self._get_cell(action.target.x, action.target.y)
            if cell.terrain == TerrainType.WALL:
                self._add_error(side, "BLOCKED", "Cannot move into wall", action.unitId)
                return GameAction(type=ActionType.WAIT, unitId=action.unitId)
        elif action.type == ActionType.ATTACK and not action.target:
            self._add_error(side, "INVALID_ATTACK", "Attack needs a target", action.unitId)
            return GameAction(type=ActionType.WAIT, unitId=action.unitId)
        
        return action
    
    def _resolve_moves(self):
        """Resolve MOVE actions with collision detection"""
        moves = {}  # target_pos -> list of (unit, side, action)
        move_intents: Dict[Tuple[str, str], Pos] = {}
        
        # Collect all moves
        for action in self.blue_actions:
            if action.type == ActionType.MOVE and action.target:
                unit = next((u for u in self.blue_units if u.id == action.unitId), None)
                if unit:
                    key = (action.target.x, action.target.y)
                    if key not in moves:
                        moves[key] = []
                    moves[key].append((unit, "BLUE", action))
                    move_intents[("BLUE", unit.id)] = action.target
        
        for action in self.red_actions:
            if action.type == ActionType.MOVE and action.target:
                unit = next((u for u in self.red_units if u.id == action.unitId), None)
                if unit:
                    key = (action.target.x, action.target.y)
                    if key not in moves:
                        moves[key] = []
                    moves[key].append((unit, "RED", action))
                    move_intents[("RED", unit.id)] = action.target
        
        pos_to_unit = {(u.pos.x, u.pos.y): u for u in self.blue_units + self.red_units}

        blocked = set()

        # Collisions: multiple movers to same target
        for pos, units_list in moves.items():
            if len(units_list) > 1:
                for unit, side, action in units_list:
                    blocked.add((side, unit.id))
                    self._add_error(side, "COLLISION", "Move blocked by collision", unit.id)
                    self._log(side, f"单位 {unit.id} 移动到 {pos[0]},{pos[1]} 发生碰撞")

        # Block moves into stationary occupied cells
        for (side, unit_id), target in move_intents.items():
            if (side, unit_id) in blocked:
                continue
            occupant = pos_to_unit.get((target.x, target.y))
            if occupant and (occupant.side, occupant.id) not in move_intents:
                blocked.add((side, unit_id))
                self._add_error(side, "OCCUPIED", "Move blocked by occupied cell", unit_id)
                self._log(side, f"单位 {unit_id} 移动路径被占领")

        # Propagate blocks if targeting a blocked mover
        changed = True
        while changed:
            changed = False
            for (side, unit_id), target in move_intents.items():
                if (side, unit_id) in blocked:
                    continue
                occupant = pos_to_unit.get((target.x, target.y))
                if occupant and (occupant.side, occupant.id) in blocked:
                    blocked.add((side, unit_id))
                    self._add_error(side, "OCCUPIED", "Move blocked by occupied cell", unit_id)
                    self._log(side, f"单位 {unit_id} 移动路径被阻塞")
                    changed = True

        # Apply remaining moves
        for (side, unit_id), target in move_intents.items():
            if (side, unit_id) in blocked:
                continue
            units = self.blue_units if side == "BLUE" else self.red_units
            unit = next((u for u in units if u.id == unit_id), None)
            if unit:
                old_pos = (unit.pos.x, unit.pos.y)
                unit.pos = target
                self._log(side, f"单位 {unit_id} 从 {old_pos} 移动到 ({target.x}, {target.y})")
    
    def _resolve_pickups(self):
        """Resolve PICKUP and DELIVER actions"""
        self._resolve_pickups_for_side(self.blue_actions, "BLUE")
        self._resolve_pickups_for_side(self.red_actions, "RED")

    def _resolve_pickups_for_side(self, actions: List[GameAction], side: str):
        units = self.blue_units if side == "BLUE" else self.red_units
        for action in actions:
            unit = next((u for u in units if u.id == action.unitId), None)
            if not unit:
                continue

            if action.type == ActionType.PICKUP:
                if self.relic.pos and self._dist(unit.pos, self.relic.pos) == 0:
                    unit.carrying = True
                    self.relic.pos = None
                    self._log(side, f"单位 {unit.id} 拾取了圣物")
            elif action.type == ActionType.DROP:
                if unit.carrying and self.relic.pos is None:
                    unit.carrying = False
                    self.relic.pos = Pos(x=unit.pos.x, y=unit.pos.y)
                    self._log(side, f"单位 {unit.id} 丢弃了圣物")
            elif action.type == ActionType.DELIVER:
                base = self.blue_base if side == "BLUE" else self.red_base
                if unit.carrying and self._dist(unit.pos, base.pos) <= 1:
                    unit.carrying = False
                    if side == "BLUE":
                        self.blue_vp += 30
                    else:
                        self.red_vp += 30
                    self.relic.cooldown = 3
                    self._log(side, f"单位 {unit.id} 成功交付圣物！+30 VP")
    
    def _resolve_attacks(self):
        """Resolve ATTACK actions"""
        self._resolve_attacks_for_side(self.blue_actions, "BLUE")
        self._resolve_attacks_for_side(self.red_actions, "RED")

    def _resolve_attacks_for_side(self, actions: List[GameAction], side: str):
        units = self.blue_units if side == "BLUE" else self.red_units
        enemy_units = self.red_units if side == "BLUE" else self.blue_units
        enemy_base = self.red_base if side == "BLUE" else self.blue_base
        for action in actions:
            unit = next((u for u in units if u.id == action.unitId), None)
            if not unit or action.type != ActionType.ATTACK:
                continue

            if not action.target:
                continue

            if self._dist(unit.pos, action.target) > 1:
                self._add_error(side, "OUT_OF_RANGE", "Attack target out of range", unit.id)
                continue

            if action.target.x == enemy_base.pos.x and action.target.y == enemy_base.pos.y:
                damage = 15 if unit.type == "Raider" else 10
                enemy_base.hp = max(0, enemy_base.hp - damage)
                self._log(side, f"单位 {unit.id} 攻击了敌方基地，造成 {damage} 点伤害")
                continue

            target_unit = next(
                (u for u in enemy_units if u.pos.x == action.target.x and u.pos.y == action.target.y),
                None
            )
            if target_unit:
                damage = 15 if unit.type == "Raider" else 10
                old_hp = target_unit.hp
                target_unit.hp = max(0, target_unit.hp - damage)
                self._log(side, f"单位 {unit.id} 攻击了敌方单位 {target_unit.id}，造成 {damage} 点伤害")
                if old_hp > 0 and target_unit.hp <= 0:
                    if side == "BLUE":
                        self.blue_vp += 10
                    else:
                        self.red_vp += 10
                    self._log(side, f"击败了敌方单位 {target_unit.id}！获得 10 VP")

    def _remove_dead_units(self):
        """Remove destroyed units and drop relic if carried"""
        def filter_units(units: List[Unit]) -> List[Unit]:
            alive = []
            for unit in units:
                if unit.hp > 0:
                    alive.append(unit)
                    continue
                if unit.carrying and self.relic.pos is None:
                    self.relic.pos = Pos(x=unit.pos.x, y=unit.pos.y)
            return alive

        self.blue_units = filter_units(self.blue_units)
        self.red_units = filter_units(self.red_units)
    
    def _resolve_gathers(self):
        """Resolve GATHER actions"""
        self._resolve_gathers_for_side(self.blue_actions, "BLUE")
        self._resolve_gathers_for_side(self.red_actions, "RED")

    def _resolve_gathers_for_side(self, actions: List[GameAction], side: str):
        units = self.blue_units if side == "BLUE" else self.red_units
        for action in actions:
            unit = next((u for u in units if u.id == action.unitId), None)
            if not unit or action.type != ActionType.GATHER:
                continue

            cell = self._get_cell(unit.pos.x, unit.pos.y)
            if cell.terrain == TerrainType.RESOURCE and cell.resourceAmount > 0:
                if side == "BLUE":
                    self.blue_res += 2
                else:
                    self.red_res += 2
                cell.resourceAmount = max(0, cell.resourceAmount - 2)
                self._log(side, f"单位 {unit.id} 采集了 2 点资源")
    
    def _resolve_beacon(self):
        """Resolve beacon scoring"""
        beacon_pos = Pos(x=6, y=2)
        blue_on_beacon = any(u.pos.x == beacon_pos.x and u.pos.y == beacon_pos.y for u in self.blue_units)
        red_on_beacon = any(u.pos.x == beacon_pos.x and u.pos.y == beacon_pos.y for u in self.red_units)
        
        if blue_on_beacon and not red_on_beacon:
            if self.beacon.owner == "BLUE":
                self.beacon.hold_streak += 1
            else:
                self.beacon.owner = "BLUE"
                self.beacon.hold_streak = 1
                self._log("BLUE", "我方占领了信标！")
                self._log("RED", "敌方占领了信标！")
        elif red_on_beacon and not blue_on_beacon:
            if self.beacon.owner == "RED":
                self.beacon.hold_streak += 1
            else:
                self.beacon.owner = "RED"
                self.beacon.hold_streak = 1
                self._log("RED", "我方占领了信标！")
                self._log("BLUE", "敌方占领了信标！")
        elif not blue_on_beacon and not red_on_beacon:
            # Neutral
            if self.beacon.owner:
                self._log("BLUE", "信标变为中立状态")
                self._log("RED", "信标变为中立状态")
            self.beacon.owner = None
            self.beacon.hold_streak = 0
        # If both on beacon, contested - no change
        
        # Award VP
        if self.beacon.owner == "BLUE" and self.beacon.hold_streak >= 2:
            self.blue_vp += 6
            self._log("BLUE", "信标产出 +6 VP")
        elif self.beacon.owner == "RED" and self.beacon.hold_streak >= 2:
            self.red_vp += 6
            self._log("RED", "信标产出 +6 VP")
    
    def _resolve_relic_respawn(self):
        """Handle relic respawn cooldown"""
        if self.relic.cooldown > 0:
            self.relic.cooldown -= 1
            if self.relic.cooldown == 0:
                self.relic.pos = Pos(x=6, y=6)
    
    def _passive_income(self):
        """Add passive resource income"""
        self.blue_res += 1
        self.red_res += 1
        self._log("BLUE", "被动收入 +1 资源")
        self._log("RED", "被动收入 +1 资源")
    
    def _dist(self, p1: Pos, p2: Pos) -> int:
        """Manhattan distance"""
        return abs(p1.x - p2.x) + abs(p1.y - p2.y)
    
    def _get_cell(self, x: int, y: int) -> Cell:
        """Get cell at position"""
        if not self._in_bounds(x, y):
            raise ValueError("Cell out of bounds")
        idx = y * GRID_SIZE + x
        return self.cells[idx]

    def _in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE
    
    def _add_error(self, side: str, code: str, msg: str, unit_id: str = None):
        """Add error to error list"""
        error = {"code": code, "msg": msg}
        if unit_id:
            error["unit_id"] = unit_id
        
        if side == "BLUE":
            self.blue_errors.append(error)
        else:
            self.red_errors.append(error)

    def _log(self, side: str, msg: str):
        """Add message to battle log"""
        if side == "BLUE":
            self.blue_logs.append(msg)
            if len(self.blue_logs) > 50:
                self.blue_logs.pop(0)
        else:
            self.red_logs.append(msg)
            if len(self.red_logs) > 50:
                self.red_logs.pop(0)
    
    def get_state_hash(self) -> str:
        """Compute deterministic state hash"""
        # Hash based on all game state
        state_data = {
            "turn": self.turn,
            "blue_vp": self.blue_vp,
            "blue_res": self.blue_res,
            "red_vp": self.red_vp,
            "red_res": self.red_res,
            "blue_units": [u.model_dump() for u in self.blue_units],
            "red_units": [u.model_dump() for u in self.red_units],
            "beacon": self.beacon.model_dump(),
            "relic": self.relic.model_dump()
        }
        return hashlib.sha256(json.dumps(state_data, sort_keys=True).encode()).hexdigest()[:16]


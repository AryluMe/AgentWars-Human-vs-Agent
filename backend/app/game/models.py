"""
Game Data Models
"""
from typing import Literal, Optional, List
from pydantic import BaseModel
from enum import IntEnum

class TerrainType(IntEnum):
    EMPTY = 0
    WALL = 1
    RESOURCE = 2
    BASE = 3
    BEACON = 4
    RELIC_SPAWN = 5

class FogStatus(IntEnum):
    UNKNOWN = 0
    MEMORY = 1
    VISIBLE = 2

class ActionType:
    MOVE = "MOVE"
    ATTACK = "ATTACK"
    GATHER = "GATHER"
    PICKUP = "PICKUP"
    DROP = "DROP"
    DELIVER = "DELIVER"
    PING = "PING"
    USE_SMOKE = "USE_SMOKE"
    USE_REPAIR = "USE_REPAIR"
    WAIT = "WAIT"

class Pos(BaseModel):
    x: int
    y: int

class Unit(BaseModel):
    id: str
    type: Literal["Scout", "Raider"]
    hp: int
    maxHp: int
    pos: Pos
    carrying: bool
    side: Literal["BLUE", "RED"]

class Base(BaseModel):
    hp: int
    maxHp: int
    pos: Pos

class Cell(BaseModel):
    x: int
    y: int
    terrain: int  # TerrainType enum
    vis: int  # FogStatus enum
    unit: Optional[Unit] = None
    relic: Optional[bool] = None
    smoke: Optional[bool] = None
    resourceAmount: Optional[int] = None
    last_seen_turn: Optional[int] = None

class GameAction(BaseModel):
    type: str  # ActionType
    unitId: str
    target: Optional[Pos] = None
    targetUnitId: Optional[str] = None

class BeaconState(BaseModel):
    hold_streak: int = 0
    owner: Optional[Literal["BLUE", "RED"]] = None

class RelicState(BaseModel):
    cooldown: int = 0
    pos: Optional[Pos] = None

class PlayerState(BaseModel):
    side: Literal["BLUE", "RED"]
    vp: int
    res: int
    base: Base
    units: List[Unit]

class GameStateResponse(BaseModel):
    match_id: str
    seed: int
    turn: int
    phase: Literal["ACTION", "RESOLVE", "END"]
    time_left_ms: int
    self: PlayerState
    map_view: List[Cell]
    public: dict
    errors_since_last: List[dict]
    turn_state: dict = {}
    history: List[str] = []
    rule_hash: str = "v0.1"
    state_hash: str

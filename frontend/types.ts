export enum ActionType {
  MOVE = 'MOVE',
  ATTACK = 'ATTACK',
  GATHER = 'GATHER',
  PICKUP = 'PICKUP',
  DROP = 'DROP',
  DELIVER = 'DELIVER',
  PING = 'PING',
  USE_SMOKE = 'USE_SMOKE',
  USE_REPAIR = 'USE_REPAIR',
  WAIT = 'WAIT'
}

export enum TerrainType {
  EMPTY = 0,
  WALL = 1,
  RESOURCE = 2,
  BASE = 3,
  BEACON = 4,
  RELIC_SPAWN = 5
}

export enum FogStatus {
  UNKNOWN = 0,
  MEMORY = 1,
  VISIBLE = 2
}

export interface Pos {
  x: number;
  y: number;
}

export interface Unit {
  id: string; // 1 or 2 usually
  type: 'Scout' | 'Raider';
  hp: number;
  maxHp: number;
  pos: Pos;
  carrying: boolean; // Has Relic?
  side: 'BLUE' | 'RED';
}

export interface Cell {
  x: number;
  y: number;
  terrain: TerrainType;
  vis: FogStatus;
  unit?: Unit;
  relic?: boolean;
  smoke?: boolean;
  resourceAmount?: number;
  last_seen_turn?: number;
}

export interface GameState {
  match_id: string;
  seed: number;
  turn: number;
  phase: 'ACTION' | 'RESOLVE' | 'END';
  time_left_ms: number;
  turn_state?: { match_ready: boolean; self_submitted: boolean; enemy_submitted: boolean };
  
  self: {
    side: 'BLUE' | 'RED';
    vp: number;
    res: number;
    base: { hp: number; pos: Pos; maxHp: number };
    units: Unit[];
  };

  // 1D array of 13x13 = 169 cells
  map_view: Cell[];

  public: {
    beacon: { hold_streak: number; owner: 'BLUE' | 'RED' | null };
    relic: { cooldown: number; pos: Pos | null }; // Global truth for mock
  };

  errors_since_last: Array<{ code: string; msg: string; unit_id?: string }>;
  history: Array<string>; // Battle logs/History
}

export interface GameAction {
  type: ActionType;
  unitId: string;
  target?: Pos;
  targetUnitId?: string;
}

export interface RpaQueueItem {
  id: string;
  action: GameAction;
}

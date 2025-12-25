import { GameState, GameAction, Unit, Cell, TerrainType, FogStatus, ActionType, Pos } from './types';

const GRID_SIZE = 13;
const MAX_TURNS = 200;
const INITIAL_VP = 0;
const INITIAL_RES = 5;
const WIN_VP = 100;

export const INITIAL_STATE: GameState = {
  match_id: 'MOCK-001',
  seed: 12345,
  turn: 1,
  phase: 'ACTION',
  time_left_ms: -1,  // 无时间限制（回合制）
  self: {
    side: 'BLUE',
    vp: INITIAL_VP,
    res: INITIAL_RES,
    base: { hp: 120, maxHp: 120, pos: { x: 1, y: 6 } }, // Left side middle
    units: [
      { id: '1', type: 'Scout', hp: 30, maxHp: 30, pos: { x: 2, y: 5 }, carrying: false, side: 'BLUE' },
      { id: '2', type: 'Raider', hp: 50, maxHp: 50, pos: { x: 2, y: 7 }, carrying: false, side: 'BLUE' }
    ]
  },
  map_view: [],
  public: {
    beacon: { hold_streak: 0, owner: null },
    relic: { cooldown: 0, pos: { x: 6, y: 6 } } // Center
  },
  errors_since_last: [],
  history: []
};

// Initialize Map
const initMap = (): Cell[] => {
  const cells: Cell[] = [];
  for (let y = 0; y < GRID_SIZE; y++) {
    for (let x = 0; x < GRID_SIZE; x++) {
      let terrain = TerrainType.EMPTY;
      if (x === 6 && y === 6) terrain = TerrainType.RELIC_SPAWN;
      if (x === 6 && y === 2) terrain = TerrainType.BEACON; // Top middle
      if ((x === 3 && y === 3) || (x === 9 && y === 9)) terrain = TerrainType.RESOURCE;
      if (Math.random() > 0.85) terrain = TerrainType.WALL; // Simple random walls based on seed ideally
      
      // Override for bases
      if (x === 1 && y === 6) terrain = TerrainType.BASE;
      if (x === 11 && y === 6) terrain = TerrainType.BASE; // Enemy base

      cells.push({
        x, y,
        terrain,
        vis: FogStatus.UNKNOWN,
        resourceAmount: terrain === TerrainType.RESOURCE ? 100 : 0
      });
    }
  }
  return cells;
};

INITIAL_STATE.map_view = initMap();

// Helper to get index
function idx(x: number, y: number): number {
  return y * GRID_SIZE + x;
}

function dist(p1: Pos, p2: Pos): number {
  return Math.abs(p1.x - p2.x) + Math.abs(p1.y - p2.y);
}

// Update Fog
function updateFog(state: GameState) {
  // Clear visible to memory
  state.map_view.forEach(c => {
    if (c.vis === FogStatus.VISIBLE) c.vis = FogStatus.MEMORY;
    c.unit = undefined; // Hide units in memory
    c.relic = false;
  });

  // Calculate vision
  const visionSources = [
    { pos: state.self.base.pos, range: 4 },
    ...state.self.units.map(u => ({ pos: u.pos, range: u.type === 'Scout' ? 5 : 3 }))
  ];

  visionSources.forEach(src => {
    for (let y = 0; y < GRID_SIZE; y++) {
      for (let x = 0; x < GRID_SIZE; x++) {
        if (dist(src.pos, { x, y }) <= src.range) {
          const cell = state.map_view[idx(x, y)];
          cell.vis = FogStatus.VISIBLE;
          cell.last_seen_turn = state.turn;
          
          // Show units
          const unitHere = state.self.units.find(u => u.pos.x === x && u.pos.y === y);
          if (unitHere) cell.unit = unitHere;

          // Show Relic
          if (state.public.relic.pos && state.public.relic.pos.x === x && state.public.relic.pos.y === y) {
            cell.relic = true;
          }
        }
      }
    }
  });
}

// 初始化视野（开局时应该能看到己方单位）
updateFog(INITIAL_STATE);

export const processMockTurn = (prevState: GameState, actions: GameAction[]): GameState => {
  // Deep copy state
  const newState = JSON.parse(JSON.stringify(prevState)) as GameState;
  newState.errors_since_last = [];
  
  const sideLogs: string[] = [`--- 第 ${newState.turn} 回合结算 ---`];
  const log = (msg: string) => sideLogs.push(msg);

  // 1. Process Actions
  actions.forEach(act => {
    const unit = newState.self.units.find(u => u.id === act.unitId);
    if (!unit) {
      newState.errors_since_last.push({ code: 'UNIT_NOT_FOUND', msg: '找不到单位', unit_id: act.unitId });
      return;
    }

    if (act.type === ActionType.MOVE && act.target) {
      // Basic validation
      if (dist(unit.pos, act.target) !== 1) {
        newState.errors_since_last.push({ code: 'INVALID_MOVE', msg: '移动距离过远', unit_id: unit.id });
      } else {
        const cell = newState.map_view[idx(act.target.x, act.target.y)];
        if (cell.terrain === TerrainType.WALL) {
          newState.errors_since_last.push({ code: 'BLOCKED', msg: '撞墙', unit_id: unit.id });
        } else {
          const oldPos = `(${unit.pos.x},${unit.pos.y})`;
          unit.pos = { ...act.target };
          log(`单位 ${unit.id} 从 ${oldPos} 移动到 (${unit.pos.x},${unit.pos.y})`);
        }
      }
    }
    
    // Simplistic implementations for other actions
    if (act.type === ActionType.PICKUP) {
      if (newState.public.relic.pos && dist(unit.pos, newState.public.relic.pos) === 0) {
        unit.carrying = true;
        newState.public.relic.pos = null; // Picked up
        log(`单位 ${unit.id} 拾取了圣物`);
      }
    }

    if (act.type === ActionType.DELIVER) {
        if (unit.carrying && dist(unit.pos, newState.self.base.pos) <= 1) {
            unit.carrying = false;
            newState.self.vp += 30;
            newState.public.relic.cooldown = 3;
            log(`单位 ${unit.id} 成功交付圣物！+30 VP`);
        }
    }

    if (act.type === ActionType.GATHER) {
        const cell = newState.map_view[idx(unit.pos.x, unit.pos.y)];
        if (cell.terrain === TerrainType.RESOURCE) {
            newState.self.res += 2;
            log(`单位 ${unit.id} 采集了 2 点资源`);
        }
    }

    if (act.type === ActionType.ATTACK && act.target) {
        // Mock attack logic (simplified: only against base if provided or units in sight)
        // Since mock only tracks self units easily, we only implement base attack for now
        // to match the winning condition requirement
        const enemyBasePos = { x: 11, y: 6 }; // Assuming standard positions
        if (act.target.x === enemyBasePos.x && act.target.y === enemyBasePos.y) {
            const distToBase = dist(unit.pos, act.target);
            if (distToBase <= 1) {
                const damage = unit.type === 'Raider' ? 15 : 10;
                // In mock mode, we don't track enemy base HP explicitly in PlayerState
                // but let's assume it exists for consistent logging
                log(`单位 ${unit.id} 攻击了敌方基地，造成 ${damage} 点伤害`);
            }
        }
    }
  });

  // 2. Environment Updates
  newState.self.res += 1; // Passive income
  log(`被动收入 +1 资源`);
  newState.turn += 1;

  // Beacon Logic
  const beaconPos = {x:6, y:2};
  // Check if anyone on beacon (simplified: only self check for mock)
  const onBeacon = newState.self.units.some(u => u.pos.x === beaconPos.x && u.pos.y === beaconPos.y);
  if (onBeacon) {
      if (newState.public.beacon.owner === newState.self.side) {
          newState.public.beacon.hold_streak++;
      } else {
          newState.public.beacon.owner = newState.self.side;
          newState.public.beacon.hold_streak = 1;
          log(`我方占领了信标！`);
      }
  } else {
      if (newState.public.beacon.owner) {
          log(`信标变为中立状态`);
      }
      newState.public.beacon.owner = null;
      newState.public.beacon.hold_streak = 0;
  }

  if (newState.public.beacon.owner === newState.self.side && newState.public.beacon.hold_streak >= 2) {
      newState.self.vp += 6;
      log(`信标产出 +6 VP`);
  }

  // Relic Respawn
  if (newState.public.relic.cooldown > 0) {
      newState.public.relic.cooldown--;
      if (newState.public.relic.cooldown === 0) {
          newState.public.relic.pos = {x:6, y:6};
          log(`圣物已在中心重生`);
      }
  }

  // Update View Logs
  newState.history = [...sideLogs, ...newState.history].slice(0, 50);

  // 3. Update Views
  updateFog(newState);

  // 4. Check End
  if (newState.turn > MAX_TURNS || newState.self.vp >= WIN_VP || newState.self.base.hp <= 0) {
      newState.phase = 'END';
      if (newState.self.base.hp <= 0) {
          log(`我方基地已被摧毁！游戏结束。`);
      } else {
          log(`游戏结束！最终得分: ${newState.self.vp}`);
      }
  }

  return newState;
};


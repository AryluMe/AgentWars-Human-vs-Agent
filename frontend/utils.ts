import { Pos, Unit, GameState, ActionType, TerrainType } from './types';

// ===== 坐标转换工具 =====

/**
 * X坐标转字母 (0→A, 1→B, ..., 12→M)
 */
export const xToLetter = (x: number): string => {
  return String.fromCharCode(65 + x);
};

/**
 * Y坐标转数字 (0→1, 1→2, ..., 12→13)
 */
export const yToNumber = (y: number): number => {
  return y + 1;
};

/**
 * 位置转坐标字符串 (如: {x:0, y:0} → "A1")
 */
export const posToCoord = (pos: Pos): string => {
  return `${xToLetter(pos.x)}${yToNumber(pos.y)}`;
};

/**
 * 坐标字符串转位置 (如: "A1" → {x:0, y:0})
 */
export const coordToPos = (coord: string): Pos | null => {
  if (!coord || coord.length < 2) return null;
  
  const letter = coord.charAt(0).toUpperCase();
  const number = parseInt(coord.slice(1));
  
  const x = letter.charCodeAt(0) - 65;
  const y = number - 1;
  
  if (x < 0 || x >= 13 || y < 0 || y >= 13) return null;
  
  return { x, y };
};

// ===== 游戏逻辑工具 =====

/**
 * 曼哈顿距离
 */
export const manhattanDist = (p1: Pos, p2: Pos): number => {
  return Math.abs(p1.x - p2.x) + Math.abs(p1.y - p2.y);
};

/**
 * 获取格子索引 (13x13网格)
 */
export const getCellIndex = (x: number, y: number): number => {
  return y * 13 + x;
};

/**
 * 计算单位可用动作
 */
export const calculateAvailableActions = (unit: Unit, state: GameState): ActionType[] => {
  const actions: ActionType[] = [ActionType.WAIT, ActionType.MOVE];
  
  const cellIdx = getCellIndex(unit.pos.x, unit.pos.y);
  const cell = state.map_view[cellIdx];
  
  if (!cell) return actions;
  
  // GATHER：在资源点上且有资源
  if (cell.terrain === TerrainType.RESOURCE && (cell.resourceAmount || 0) > 0) {
    actions.push(ActionType.GATHER);
  }
  
  // PICKUP：圣物在当前位置且未携带
  if (cell.relic && !unit.carrying) {
    actions.push(ActionType.PICKUP);
  }
  
  // DELIVER：携带圣物且靠近基地
  if (unit.carrying) {
    const distToBase = manhattanDist(unit.pos, state.self.base.pos);
    if (distToBase <= 1) {
      actions.push(ActionType.DELIVER);
    }
  }
  
  // ATTACK：始终可用
  actions.push(ActionType.ATTACK);
  
  return actions;
};

/**
 * 判断动作是否需要目标坐标
 */
export const needsTarget = (action: ActionType): boolean => {
  return [ActionType.MOVE, ActionType.ATTACK].includes(action);
};

/**
 * 判断动作是否需要目标单位ID
 */
export const needsTargetUnit = (action: ActionType): boolean => {
  return [ActionType.ATTACK].includes(action);
};

/**
 * 获取相邻格子坐标
 */
export const getAdjacentCells = (pos: Pos): Pos[] => {
  const adjacent: Pos[] = [];
  const directions = [
    { x: 0, y: -1 },  // 上
    { x: 1, y: 0 },   // 右
    { x: 0, y: 1 },   // 下
    { x: -1, y: 0 },  // 左
  ];
  
  directions.forEach(dir => {
    const newX = pos.x + dir.x;
    const newY = pos.y + dir.y;
    if (newX >= 0 && newX < 13 && newY >= 0 && newY < 13) {
      adjacent.push({ x: newX, y: newY });
    }
  });
  
  return adjacent;
};

/**
 * 检查格子是否可移动
 */
export const isCellWalkable = (cell: any): boolean => {
  if (!cell) return false;
  return cell.terrain !== TerrainType.WALL;
};




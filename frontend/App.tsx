import React, { useState, useEffect } from 'react';
import { HashRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import { GameState, GameAction, ActionType, Unit, Cell } from './types';
import { INITIAL_STATE, processMockTurn } from './engine';
import { IconBase, IconScout, IconRaider, IconBeacon, IconResource, IconRelic, IconRock, OverlayFogUnknown, OverlayFogMemory, OverlaySmoke } from './assets';
import { 
  xToLetter, 
  yToNumber, 
  posToCoord, 
  coordToPos, 
  calculateAvailableActions, 
  needsTarget,
  getAdjacentCells,
  getCellIndex
} from './utils';

// --- UI TRANSLATION MAP ---
const ActionLabels: Record<string, string> = {
  MOVE: '移动 (MOVE)',
  ATTACK: '攻击 (ATTACK)',
  GATHER: '采集 (GATHER)',
  PICKUP: '拾取 (PICKUP)',
  DROP: '丢弃 (DROP)',
  DELIVER: '交付 (DELIVER)',
  PING: '信号 (PING)',
  USE_SMOKE: '烟雾 (SMOKE)',
  USE_REPAIR: '维修 (REPAIR)',
  WAIT: '待机 (WAIT)'
};

// --- COMPONENTS ---

// 0. Notification Popup
const NotificationPopup = ({ notification, onClose }: { notification: any, onClose: () => void }) => {
  if (!notification) return null;

  const bgColor = {
    info: 'bg-blue-600',
    success: 'bg-green-600',
    warning: 'bg-yellow-600',
    ready: 'bg-purple-600',
    start: 'bg-indigo-600'
  }[notification.type as 'info' | 'success' | 'warning' | 'ready' | 'start'] || 'bg-gray-800';

  return (
    <div className="fixed inset-0 flex items-center justify-center z-[100] pointer-events-none animate-in fade-in zoom-in duration-300">
      <div className={`${bgColor} text-white px-8 py-4 rounded-xl shadow-2xl border-2 border-white/20 flex flex-col items-center gap-2 transform transition-all`}>
        {notification.type === 'ready' && <div className="text-3xl">⏳</div>}
        {notification.type === 'start' && <div className="text-3xl">⚔️</div>}
        {notification.type === 'success' && <div className="text-3xl">✅</div>}
        <div className="text-xl font-bold tracking-wider">{notification.message}</div>
      </div>
    </div>
  );
};

// AI Status Component
const AIStatusIndicator = ({ aiStatus }: { aiStatus: any }) => {
  if (!aiStatus || !aiStatus.status) return null;
  
  const statusColors: Record<string, string> = {
    '思考中': 'text-yellow-400',
    '已提交': 'text-green-400',
    '等待中': 'text-gray-400'
  };
  
  const statusIcons: Record<string, string> = {
    '思考中': '🤔',
    '已提交': '✓',
    '等待中': '⏳'
  };
  
  const color = statusColors[aiStatus.status] || 'text-gray-400';
  const icon = statusIcons[aiStatus.status] || '•';
  
  return (
    <div className="flex items-center gap-2 text-xs bg-gray-800 px-3 py-1.5 rounded border border-gray-700">
      <span className="text-lg">{icon}</span>
      <div className="flex flex-col">
        <span className="text-gray-400 text-[10px]">人工智能</span>
        <span className={`font-semibold ${color}`}>{aiStatus.message || aiStatus.status}</span>
      </div>
    </div>
  );
};

// 1. TOP BAR
const TopBar = ({ state, mockMode, setMockMode, onCreate, onJoin, matchId, setMatchId, baseUrl, setBaseUrl, onRefresh, aiStatus }: any) => {
  const timerText = state.time_left_ms === -1 ? 'INF' : `${Math.max(0, Math.ceil(state.time_left_ms / 1000))}s`;
  const turnStatus = state.phase === 'END' ? '游戏结束' : '回合制对战';
  
  return (
    <div className="h-16 bg-gray-900 text-white flex items-center px-4 justify-between border-b border-gray-700">
      <div className="flex gap-4 items-center">
        <div className="text-xl font-bold">暗影中继 (Shadow Relay)</div>
        <div className="flex gap-2 text-sm bg-gray-800 p-2 rounded">
          <span>Timer: <span id="TimerLabel" className="text-cyan-400 font-mono">{timerText}</span></span>
          <span>回合: <span id="TurnLabel" className="text-yellow-400 font-mono">{state.turn}</span></span>
          <span>状态: <span id="StatusLabel" className="text-green-400 font-mono">{turnStatus}</span></span>
        </div>
        <div className="text-sm">
          分数(VP): <span className="text-blue-400 font-bold">{state.self.vp}</span>
          {' | '}
          资源: <span className="text-green-400 font-bold">{state.self.res}</span>
        </div>
        {!mockMode && <AIStatusIndicator aiStatus={aiStatus} />}
      </div>

      <div className="flex gap-2 items-center">
         <input
           id="BaseUrlInput"
           value={baseUrl}
           onChange={e => setBaseUrl(e.target.value)}
           placeholder="http://<server-ip>:8000"
           className="bg-gray-700 text-xs p-1 w-56 rounded font-mono"
           disabled={mockMode}
         />
         <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" id="ModeToggle" checked={mockMode} onChange={(e) => setMockMode(e.target.checked)} className="form-checkbox" />
            <span className="text-xs">MOCK模式</span>
         </label>
         <button id="CreateBtn" onClick={onCreate} className="bg-green-600 hover:bg-green-500 px-3 py-1 rounded text-xs" disabled={mockMode}>创建</button>
         <input id="MatchIdInput" value={matchId} onChange={e => setMatchId(e.target.value)} placeholder="比赛 ID" className="bg-gray-700 text-xs p-1 w-24 rounded" />
         <button id="JoinBtn" onClick={onJoin} className="bg-blue-600 hover:bg-blue-500 px-3 py-1 rounded text-xs" disabled={mockMode}>加入</button>
         <button id="RefreshBtn" onClick={onRefresh} className="bg-purple-600 hover:bg-purple-500 px-3 py-1 rounded text-xs" disabled={mockMode} title="刷新游戏状态">🔄 刷新</button>
      </div>
      
      <div className="flex gap-2 text-xs">
          <Link to="/" className="hover:text-blue-300">对战</Link>
          <Link to="/rpa" className="hover:text-blue-300">教程/文档</Link>
          <Link to="/probe" className="hover:text-blue-300">探针</Link>
      </div>
    </div>
  );
};

// 2. LEFT PANEL (Unit List)
const LeftPanel = ({ units, mySide }: { units: any[], mySide: string }) => {
  return (
    <div className="w-64 bg-gray-800 text-gray-200 border-r border-gray-700 p-2 flex flex-col gap-2 overflow-y-auto">
      <h3 className="font-bold text-gray-400 text-xs uppercase tracking-wider mb-1">我方单位</h3>
      {units.map((u, idx) => (
        <div key={u.id} id={`UnitRow-${idx + 1}`} className="bg-gray-700 p-2 rounded flex gap-3 text-sm border border-gray-600">
          <div className="w-10 h-10 bg-gray-900 rounded flex items-center justify-center shrink-0">
            {u.type === 'Scout' 
              ? <IconScout className="w-4/5 h-4/5" fill={mySide === 'BLUE' ? '#60A5FA' : '#F87171'} /> 
              : <IconRaider className="w-4/5 h-4/5" fill={mySide === 'BLUE' ? '#3B82F6' : '#DC2626'} />
            }
          </div>
          <div className="flex-1 flex flex-col gap-0.5">
            <div className="flex justify-between font-bold">
               <span id={`UnitId-${idx+1}`}>{u.type} #{u.id}</span>
               <span id={`HP-${idx+1}`} className={u.hp < u.maxHp * 0.3 ? "text-red-400" : "text-green-400"}>{u.hp}/{u.maxHp}</span>
            </div>
            <div className="flex justify-between text-[11px] text-gray-400">
               <span id={`Pos-${idx+1}`}>坐标: {posToCoord(u.pos)}</span>
               <span id={`Carry-${idx+1}`}>{u.carrying ? "🏺 携带中" : "空闲"}</span>
            </div>
          </div>
        </div>
      ))}

      <div className="mt-4 border-t border-gray-700 pt-4 pb-2">
        <h3 className="font-bold text-gray-400 text-xs uppercase tracking-wider mb-3">地图图例</h3>
        <div className="flex flex-col gap-3 text-xs">
          <div className="flex items-center gap-3 bg-gray-900/50 p-2 rounded">
            <div className="w-6 h-6 shrink-0 flex items-center justify-center bg-gray-800 rounded"><IconBase className="w-4 h-4" fill="#3B82F6" /></div>
            <div><span className="text-blue-400 font-bold">基地</span><p className="text-gray-500 text-[10px]">出生点/圣物交付点</p></div>
          </div>
          <div className="flex items-center gap-3 bg-gray-900/50 p-2 rounded">
            <div className="w-6 h-6 shrink-0 flex items-center justify-center bg-gray-800 rounded"><IconBeacon className="w-4 h-4" /></div>
            <div><span className="text-yellow-400 font-bold">信标</span><p className="text-gray-500 text-[10px]">占领获得 VP 分数</p></div>
          </div>
          <div className="flex items-center gap-3 bg-gray-900/50 p-2 rounded">
            <div className="w-6 h-6 shrink-0 flex items-center justify-center bg-gray-800 rounded"><IconResource className="w-4 h-4" /></div>
            <div><span className="text-green-400 font-bold">资源点</span><p className="text-gray-500 text-[10px]">执行采集获得资源</p></div>
          </div>
          <div className="flex items-center gap-3 bg-gray-900/50 p-2 rounded">
            <div className="w-6 h-6 shrink-0 flex items-center justify-center bg-gray-800 rounded"><IconRelic className="w-4 h-4" /></div>
            <div><span className="text-purple-400 font-bold">圣物</span><p className="text-gray-500 text-[10px]">运回基地 +30 VP</p></div>
          </div>
          <div className="flex items-center gap-3 bg-gray-900/50 p-2 rounded">
            <div className="w-6 h-6 shrink-0 flex items-center justify-center bg-gray-600 rounded"></div>
            <div><span className="text-gray-400 font-bold">墙壁</span><p className="text-gray-500 text-[10px]">阻挡移动</p></div>
          </div>
        </div>
      </div>
    </div>
  );
};

// 3. CENTER (Grid) - 带坐标系统和点击交互
const Grid = ({ mapView, selectedUnit, onCellClick, mySide, ownBasePos, ownBase }: { 
  mapView: any[], 
  selectedUnit: Unit | null,
  onCellClick: (cell: Cell) => void,
  mySide: string,
  ownBasePos: { x: number; y: number },
  ownBase: { hp: number; maxHp: number }
}) => {
  return (
    <div className="flex-1 bg-gray-900 flex items-center justify-center overflow-auto p-4">
      <div className="flex items-center gap-2">
        {/* 左侧纵向坐标 */}
        <div className="flex flex-col justify-around text-gray-400 text-sm font-mono" style={{height: '600px'}}>
          {Array.from({length: 13}, (_, i) => (
            <div key={i} className="flex items-center justify-center" style={{height: 'calc(600px / 13)'}}>
              {yToNumber(i)}
            </div>
          ))}
        </div>
        
        {/* 中间棋盘区域 */}
        <div className="flex flex-col">
          {/* 顶部横向坐标 */}
          <div className="flex justify-around text-gray-400 text-sm font-mono pb-1" style={{width: '600px'}}>
            {Array.from({length: 13}, (_, i) => (
              <div key={i} className="text-center" style={{width: 'calc(600px / 13)'}}>
                {xToLetter(i)}
              </div>
            ))}
          </div>
          
          {/* 实际棋盘 */}
          <div className="grid grid-cols-13 gap-0.5 bg-gray-700 p-1 border-4 border-gray-600 shadow-2xl relative" 
               style={{ gridTemplateColumns: 'repeat(13, minmax(0, 1fr))', width: '600px', height: '600px' }}>
            {mapView.map((cell) => {
              const cellId = `cell-${cell.x}-${cell.y}`;
              const isSelected = selectedUnit && cell.unit?.id === selectedUnit.id;
              const isOwnUnit = cell.unit && cell.unit.side === mySide;
              
              // Render Logic
              let content = null;
              let overlay = null;
              
              if (cell.vis === 0) { // Unknown
                 overlay = <OverlayFogUnknown className="w-full h-full absolute inset-0 opacity-90" />;
              } else if (cell.vis === 1) { // Memory
                 overlay = <OverlayFogMemory className="w-full h-full absolute inset-0 opacity-60" />;
              }

              // Terrain Base
              let bgClass = "bg-gray-800";
              if (cell.terrain === 1) bgClass = "bg-gray-600"; // Wall
              if (cell.terrain === 2) content = <IconResource className="w-3/4 h-3/4 mx-auto" />;
              if (cell.terrain === 3) {
                const isOwnBase = cell.x === ownBasePos.x && cell.y === ownBasePos.y;
                const myColor = mySide === 'BLUE' ? '#3B82F6' : '#DC2626';
                const enemyColor = mySide === 'BLUE' ? '#DC2626' : '#3B82F6';
                content = (
                  <div className="relative w-full h-full flex items-center justify-center">
                    <IconBase className="w-3/4 h-3/4" fill={isOwnBase ? myColor : enemyColor} />
                    {isOwnBase && (
                      <div className="absolute bottom-0 left-0 w-full h-2 bg-gray-900 border-t border-gray-700 z-20 overflow-hidden flex items-center">
                        <div 
                          className="h-full bg-blue-500 transition-all duration-300"
                          style={{ width: `${(ownBase.hp / ownBase.maxHp) * 100}%` }}
                        />
                        <div className="absolute inset-0 flex items-center justify-center text-[7px] font-black text-white leading-none drop-shadow-[0_1px_1px_rgba(0,0,0,0.8)]">
                          {ownBase.hp}
                        </div>
                      </div>
                    )}
                  </div>
                );
              }
              if (cell.terrain === 4) content = <IconBeacon className="w-3/4 h-3/4 mx-auto" />;
              
              // Dynamic Entities
              if (cell.relic) content = <IconRelic className="w-3/4 h-3/4 mx-auto animate-bounce" />;
              if (cell.unit) {
                 content = cell.unit.type === 'Scout' 
                   ? <IconScout className="w-3/4 h-3/4 mx-auto" fill={cell.unit.side === 'BLUE' ? '#60A5FA' : '#F87171'} /> 
                   : <IconRaider className="w-3/4 h-3/4 mx-auto" fill={cell.unit.side === 'BLUE' ? '#3B82F6' : '#DC2626'} />;
              }

              if (cell.vis === 0) {
                 content = null; // Hide content in unknown
                 bgClass = "bg-black";
              }
              if (cell.vis === 1 && cell.terrain === 1) bgClass = "bg-gray-700"; // Visible wall in memory

              // 高亮和边框样式
              let borderClass = "";
              if (isSelected) {
                borderClass = "ring-4 ring-yellow-400 ring-inset animate-pulse";
              } else if (isOwnUnit) {
                borderClass = "ring-2 ring-blue-400 ring-inset";
              } else if (cell.unit) {
                borderClass = "ring-1 ring-red-400 ring-inset";
              }

              return (
                <div 
                  key={cellId} 
                  id={cellId} 
                  className={`relative aspect-square ${bgClass} ${borderClass} flex items-center justify-center cursor-pointer hover:brightness-125 transition-all`}
                  onClick={() => onCellClick(cell)}
                >
                   {content}
                   {overlay}
                   {cell.smoke && <OverlaySmoke className="absolute inset-0 w-full h-full opacity-50 pointer-events-none" />}
                   
                   {/* 单位ID徽章 */}
                   {cell.unit && (
                     <div className={`absolute top-0 right-0 w-5 h-5 rounded-full text-white text-xs font-bold flex items-center justify-center border-2 border-white shadow-lg z-10 ${
                       cell.unit.side === 'BLUE' ? 'bg-blue-500' : 'bg-red-500'
                     }`}>
                       {cell.unit.id}
                     </div>
                   )}
                   
                   {/* 单位血量条 */}
                   {cell.unit && (
                     <div className="absolute bottom-0 left-0 w-full h-2 bg-gray-900 border-t border-gray-700 z-20 overflow-hidden flex items-center">
                       <div 
                         className={`h-full transition-all duration-300 ${
                           (cell.unit.hp / cell.unit.maxHp) > 0.5 ? 'bg-green-500' : (cell.unit.hp / cell.unit.maxHp) > 0.2 ? 'bg-yellow-500' : 'bg-red-500'
                         }`}
                         style={{ width: `${(cell.unit.hp / cell.unit.maxHp) * 100}%` }}
                       />
                       <div className="absolute inset-0 flex items-center justify-center text-[7px] font-black text-white leading-none drop-shadow-[0_1px_1px_rgba(0,0,0,0.8)]">
                         {cell.unit.hp}
                       </div>
                     </div>
                   )}
                   
                   {/* 携带圣物指示 */}
                   {cell.unit?.carrying && (
                     <div className="absolute bottom-2 left-0 w-4 h-4 z-10">
                       <IconRelic className="w-full h-full animate-bounce" />
                     </div>
                   )}
                </div>
              );
            })}
          </div>
          
          {/* 底部横向坐标 */}
          <div className="flex justify-around text-gray-400 text-sm font-mono pt-1" style={{width: '600px'}}>
            {Array.from({length: 13}, (_, i) => (
              <div key={i} className="text-center" style={{width: 'calc(600px / 13)'}}>
                {xToLetter(i)}
              </div>
            ))}
          </div>
        </div>
        
        {/* 右侧纵向坐标 */}
        <div className="flex flex-col justify-around text-gray-400 text-sm font-mono" style={{height: '600px'}}>
          {Array.from({length: 13}, (_, i) => (
            <div key={i} className="flex items-center justify-center" style={{height: 'calc(600px / 13)'}}>
              {yToNumber(i)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// 4. RIGHT PANEL (RPA Controls) - 点击式操作
const RightPanel = ({ 
  queue, 
  addToQueue, 
  clearQueue, 
  submitTurn, 
  lastError,
  selectedUnit,
  availableActions,
  currentAction,
  setCurrentAction,
  targetCoord,
  setTargetCoord,
  state,
  removeFromQueue
}: any) => {
  const [manualMode, setManualMode] = useState(false);

  const handleAddAction = () => {
    if (!selectedUnit) {
      alert('请先点击地图上的单位');
      return;
    }

    const action: GameAction = {
      type: currentAction,
      unitId: selectedUnit.id,
    };

    // 如果需要目标坐标
    if (needsTarget(currentAction)) {
      if (targetCoord) {
        const pos = coordToPos(targetCoord);
        if (pos) {
          action.target = pos;
        } else {
          alert('无效的坐标格式，请使用如 A1, B2 等');
          return;
        }
      } else {
        alert('此动作需要目标坐标 (点击地图格子或手动输入)');
        return;
      }
    }

    addToQueue(action);
  };

  return (
    <div className="w-80 bg-gray-800 border-l border-gray-700 flex flex-col h-full text-sm text-white overflow-hidden">
      {/* Scrollable Upper Part: Planning */}
      <div className="flex-1 flex flex-col overflow-hidden border-b border-gray-700">
        <div className="p-4 space-y-4 overflow-y-auto flex-1 custom-scrollbar">
          {/* 选中单位信息 */}
          <div className={`border-b border-gray-700 pb-3 ${selectedUnit ? 'bg-blue-900/30' : 'bg-gray-900/30'} p-3 rounded transition-colors shadow-inner`}>
            <div className="flex justify-between items-center mb-2">
              <h2 className="font-bold text-yellow-400">当前选中单位</h2>
              {selectedUnit && (
                <div className="w-8 h-8 bg-gray-900 rounded flex items-center justify-center border border-blue-500/30">
                  {selectedUnit.type === 'Scout' 
                    ? <IconScout className="w-3/4 h-3/4" fill={selectedUnit.side === 'BLUE' ? '#60A5FA' : '#F87171'} /> 
                    : <IconRaider className="w-3/4 h-3/4" fill={selectedUnit.side === 'BLUE' ? '#3B82F6' : '#DC2626'} />
                  }
                </div>
              )}
            </div>
            {selectedUnit ? (
              <div className="space-y-1">
                <div className="flex justify-between">
                  <span className="text-gray-300 font-bold">{selectedUnit.type} #{selectedUnit.id}</span>
                  <span className={`font-bold ${selectedUnit.hp < selectedUnit.maxHp * 0.3 ? 'text-red-400' : 'text-green-400'}`}>
                    {selectedUnit.hp}/{selectedUnit.maxHp} HP
                  </span>
                </div>
                <div className="text-xs text-gray-400">
                  位置: {posToCoord(selectedUnit.pos)} ({selectedUnit.pos.x}, {selectedUnit.pos.y})
                </div>
                {selectedUnit.carrying && (
                  <div className="text-xs text-purple-300 font-bold flex items-center gap-1 mt-1">
                    <span>🏺</span> 正在携带圣物
                  </div>
                )}
              </div>
            ) : (
              <div className="text-gray-500 italic text-center py-2 text-xs">
                点击地图上的己方单位以选择
              </div>
            )}
          </div>

          {/* 可用动作按钮 */}
          {selectedUnit && availableActions.length > 0 && (
            <div className="border-b border-gray-700 pb-3">
              <h3 className="font-bold mb-2 text-gray-400 text-[11px] uppercase tracking-wider">可用动作</h3>
              <div className="grid grid-cols-2 gap-2">
                {availableActions.map((action: ActionType) => (
                  <button
                    key={action}
                    onClick={() => {
                      setCurrentAction(action);
                      // 如果切换到不需要目标的动作，清除目标坐标
                      if (!needsTarget(action)) setTargetCoord('');
                    }}
                    className={`p-2 rounded text-[11px] font-bold transition-all border ${
                      currentAction === action 
                        ? 'bg-blue-600 border-yellow-400 ring-1 ring-yellow-400' 
                        : 'bg-gray-700 border-gray-600 hover:bg-gray-600'
                    }`}
                  >
                    {ActionLabels[action]}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 目标输入 */}
          {selectedUnit && needsTarget(currentAction) && (
            <div className="border-b border-gray-700 pb-3 animate-in fade-in slide-in-from-top-1">
              <h3 className="font-bold mb-2 text-gray-400 text-[11px] uppercase tracking-wider">目标坐标</h3>
              <div className="text-[10px] text-blue-300 mb-2 bg-blue-900/20 p-1.5 rounded border border-blue-800/50">
                {manualMode ? '请手动输入坐标 (如: A1, B2)' : '💡 点击地图格子选择目标'}
              </div>
              <div className="flex gap-2 mb-2">
                <input
                  id="TargetCoordInput"
                  type="text"
                  value={targetCoord}
                  onChange={e => setTargetCoord(e.target.value.toUpperCase())}
                  placeholder="如: A1"
                  className="flex-1 bg-gray-900 border border-gray-700 p-2 rounded text-blue-400 font-mono focus:ring-1 focus:ring-blue-500 outline-none"
                />
                <button
                  onClick={() => setManualMode(!manualMode)}
                  className={`px-3 rounded text-[10px] font-bold transition-colors ${
                    manualMode ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                  }`}
                >
                  {manualMode ? '手动' : '点击'}
                </button>
              </div>
            </div>
          )}

          {/* 添加到队列按钮 */}
          {selectedUnit && (
            <button 
              id="BtnAdd" 
              onClick={handleAddAction} 
              className="w-full bg-blue-600 hover:bg-blue-500 py-2 rounded font-bold shadow-lg shadow-blue-900/20 active:scale-95 transition-transform"
            >
              ➕ 加入指令队列
            </button>
          )}

          {/* 指令队列预览 */}
          <div className="flex flex-col overflow-hidden">
            <div className="flex justify-between items-center mb-2">
              <h2 className="font-bold text-gray-300">待执行指令</h2>
              <span className="text-xs text-gray-500 bg-gray-900 px-2 py-0.5 rounded-full border border-gray-700">{queue.length}</span>
            </div>
            <div className="space-y-2 min-h-[100px]">
               {queue.length === 0 && (
                 <div className="flex flex-col items-center justify-center py-4 bg-gray-900/20 rounded border border-dashed border-gray-700 text-gray-600">
                   <span className="text-[10px] italic">暂无指令</span>
                 </div>
               )}
               {queue.map((item: GameAction, idx: number) => {
                 const unit = state.self.units.find((u: Unit) => u.id === item.unitId);
                 return (
                   <div 
                     key={idx} 
                     id={`QueueItem-${idx+1}`}
                     className="bg-gray-900/60 p-2 rounded border border-gray-700 hover:border-blue-500 transition-all flex justify-between items-start"
                   >
                     <div className="flex-1">
                       <div className="flex items-center gap-2">
                         <span className="text-yellow-500 font-bold text-xs">#{item.unitId}</span>
                         <span className="text-green-400 text-xs font-bold">{ActionLabels[item.type]}</span>
                       </div>
                       {item.target && (
                         <div className="text-[10px] text-gray-500 mt-0.5">
                           目标: <span className="text-blue-300 font-mono">{posToCoord(item.target)}</span>
                         </div>
                       )}
                     </div>
                     <button onClick={() => removeFromQueue(idx)} className="text-gray-500 hover:text-red-400 p-1">✕</button>
                   </div>
                 );
               })}
            </div>
          </div>
        </div>
        
        {/* Fixed Footer for Actions */}
        <div className="p-4 bg-gray-900/80 border-t border-gray-700 flex gap-2">
          <button id="BtnClear" onClick={clearQueue} className="flex-1 bg-gray-700 hover:bg-gray-600 py-2 rounded text-xs transition-colors border border-gray-600">清空全部</button>
          <button
            id="BtnSubmit"
            onClick={submitTurn}
            disabled={!state.mockMode && state.turn_state?.self_submitted}
            className={`flex-[2] py-2 rounded font-bold shadow-lg transition-all border ${
              !state.mockMode && state.turn_state?.self_submitted
                ? 'bg-gray-700 border-gray-600 text-gray-400 cursor-not-allowed'
                : 'bg-green-600 hover:bg-green-500 shadow-green-900/30 border-green-500/50'
            }`}
          >
            ✓ 提交指令
          </button>
        </div>
      </div>

      {/* Lower Part: Battle Log & System Status */}
      <div className="h-2/5 flex flex-col bg-gray-950 overflow-hidden">
        <div className="p-3 bg-gray-900 border-b border-gray-800 flex justify-between items-center">
          <h3 className="text-[11px] text-gray-400 font-bold uppercase tracking-widest">战报与日志 (BATTLE LOG)</h3>
          <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
        </div>
        
        <div className="flex-1 overflow-y-auto p-3 font-mono text-[11px] space-y-1 custom-scrollbar">
           {/* Errors First (Priority) */}
           {state.errors_since_last?.map((err: any, i: number) => (
             <div key={`err-${i}`} className="text-red-400 bg-red-900/10 p-1.5 rounded border-l-2 border-red-500 mb-2">
                ⚠️ {err.code}: {err.msg}
             </div>
           ))}

           {/* Successful Event History */}
           {state.history && state.history.length > 0 ? (
             [...state.history].reverse().map((msg: string, i: number) => (
               <div key={`log-${i}`} className={`py-0.5 border-b border-gray-900/50 ${msg.startsWith('---') ? 'text-yellow-500 font-bold mt-2 pt-2 border-t border-gray-800' : 'text-gray-400'}`}>
                 <span className="text-gray-600 mr-2">[{state.turn}]</span>
                 {msg}
               </div>
             ))
           ) : (
             <div className="text-gray-700 italic py-4 text-center">系统就绪，等待对局数据...</div>
           )}
        </div>

        {/* System State Micro-display */}
        <div className="px-3 py-1.5 bg-black border-t border-gray-800 flex justify-between text-[9px] text-gray-500 font-mono">
           <span>MATCH_ID: {state.match_id || 'N/A'}</span>
           <span>PHASE: {state.phase}</span>
        </div>
      </div>
    </div>
  );
};

// --- PAGES ---

// Game Page - 带点击交互
const GamePage = ({ state, dispatch, baseUrl, setBaseUrl, aiStatus }: any) => {
  const [queue, setQueue] = useState<GameAction[]>([]);
  const [selectedUnit, setSelectedUnit] = useState<Unit | null>(null);
  const [availableActions, setAvailableActions] = useState<ActionType[]>([]);
  const [currentAction, setCurrentAction] = useState<ActionType>(ActionType.MOVE);
  const [targetCoord, setTargetCoord] = useState('');
  
  const addToQueue = (act: GameAction) => {
    setQueue([...queue, act]);
    setTargetCoord('');
  };
  
  const clearQueue = () => setQueue([]);
  
  const removeFromQueue = (idx: number) => {
    setQueue(queue.filter((_, i) => i !== idx));
  };
  
  const submitTurn = () => {
    dispatch({ type: 'SUBMIT_TURN', payload: queue });
    setQueue([]);
    setSelectedUnit(null);
    setAvailableActions([]);
  };

  // 处理格子点击
  const handleCellClick = (cell: Cell) => {
    // 如果点击的是己方单位，选中它并更新可用动作
    if (cell.unit && cell.unit.side === state.self.side) {
      setSelectedUnit(cell.unit);
      const actions = calculateAvailableActions(cell.unit, state);
      setAvailableActions(actions);
      // 重置目标坐标，除非当前动作需要目标
      setTargetCoord('');
    }
    // 如果已选中单位且点击空地或其他位置，则作为目标坐标
    else if (selectedUnit && needsTarget(currentAction)) {
      setTargetCoord(posToCoord({ x: cell.x, y: cell.y }));
    }
  };

  const lastError = state.errors_since_last[0];

  return (
    <div className="flex flex-col h-screen w-screen bg-gray-950">
      <TopBar 
         state={state} 
         mockMode={state.mockMode} 
         setMockMode={(v: boolean) => dispatch({type:'SET_MODE', payload:v})}
          matchId={state.match_id}
          setMatchId={(v: string) => dispatch({type:'SET_MATCH', payload:v})}
          onCreate={() => dispatch({type:'CREATE_MATCH'})}
          onJoin={() => dispatch({type:'JOIN_MATCH'})}
          baseUrl={baseUrl}
          setBaseUrl={setBaseUrl}
          onRefresh={() => dispatch({type:'FETCH_STATE'})}
          aiStatus={aiStatus}
      />
      <div className="flex flex-1 overflow-hidden">
        <LeftPanel units={state.self.units} mySide={state.self.side} />
        <Grid 
          mapView={state.map_view} 
          selectedUnit={selectedUnit}
          onCellClick={handleCellClick}
          mySide={state.self.side}
          ownBasePos={state.self.base.pos}
          ownBase={state.self.base}
        />
        <RightPanel 
          queue={queue} 
          addToQueue={addToQueue} 
          clearQueue={clearQueue} 
          submitTurn={submitTurn}
          lastError={lastError}
          selectedUnit={selectedUnit}
          availableActions={availableActions}
          currentAction={currentAction}
          setCurrentAction={setCurrentAction}
          targetCoord={targetCoord}
          setTargetCoord={setTargetCoord}
          state={state}
          removeFromQueue={removeFromQueue}
        />
      </div>
    </div>
  );
};

// RPA Docs Page + Quick Start
const RpaPage = () => (
  <div className="p-8 bg-white text-black h-screen overflow-auto">
    <h1 className="text-3xl font-bold mb-6 text-blue-800">快速开始与 RPA 指南</h1>
    
    <div className="bg-blue-50 p-4 rounded border-l-4 border-blue-600 mb-8">
      <h2 className="text-2xl font-bold mb-2">🚀 如何快速开始 (人类玩家)</h2>
      <ol className="list-decimal pl-5 space-y-2 text-gray-800 font-medium">
        <li>在顶部栏确认 <strong>MOCK模式</strong> 已勾选 (默认开启)。</li>
        <li>观察左侧 <strong>我方单位</strong> 面板，记住单位 ID (如 1) 和当前坐标。</li>
        <li>
          在右侧 <strong>指令构建器</strong>:
          <ul className="list-disc pl-5 text-sm text-gray-600 mt-1">
            <li>选择 <strong>单位 ID</strong> (例如: 1)。</li>
            <li>选择 <strong>执行动作</strong> (例如: 移动 MOVE)。</li>
            <li>输入 <strong>目标坐标</strong> (例如: 当前X+1)。注意不要撞墙。</li>
            <li>点击 <strong>加入队列</strong> 按钮。</li>
          </ul>
        </li>
        <li>点击右下角的绿色 <strong>提交回合</strong> 按钮。</li>
        <li>观察中间地图，单位位置将更新，迷雾将被揭开。</li>
      </ol>
    </div>

    <hr className="my-6" />

    <h2 className="text-xl font-bold mt-4">RPA 集成参考 (关键 DOM ID)</h2>
    <p className="text-gray-600 text-sm mb-4">以下 ID 保证在版本更新中保持不变，供自动化脚本使用。</p>
    
    <div className="grid grid-cols-2 gap-4">
      <div className="bg-gray-100 p-4 rounded">
        <h3 className="font-bold text-gray-700">顶部栏 (TopBar)</h3>
        <ul className="list-disc pl-5 font-mono text-xs text-gray-600">
          <li>TurnLabel (当前回合)</li>
          <li>TimerLabel (倒计时)</li>
          <li>ModeToggle (模式切换)</li>
          <li>MatchIdInput (比赛ID)</li>
          <li>JoinBtn (加入按钮)</li>
        </ul>
      </div>

      <div className="bg-gray-100 p-4 rounded">
        <h3 className="font-bold text-gray-700">控制面板 (Controls)</h3>
        <ul className="list-disc pl-5 font-mono text-xs text-gray-600">
          <li>SelectUnit (单位选择下拉)</li>
          <li>SelectAction (动作选择下拉)</li>
          <li>InputX, InputY (坐标输入)</li>
          <li>BtnAdd (加入队列)</li>
          <li>BtnSubmit (提交回合)</li>
        </ul>
      </div>

      <div className="bg-gray-100 p-4 rounded">
        <h3 className="font-bold text-gray-700">输出与反馈 (Output)</h3>
        <ul className="list-disc pl-5 font-mono text-xs text-gray-600">
          <li>QueueItem-1...N (队列项)</li>
          <li>LastErrorBox (错误信息框)</li>
        </ul>
      </div>
       <div className="bg-gray-100 p-4 rounded">
        <h3 className="font-bold text-gray-700">网格 (Grid)</h3>
        <ul className="list-disc pl-5 font-mono text-xs text-gray-600">
          <li>cell-x-y (例如 cell-0-0 到 cell-12-12)</li>
        </ul>
      </div>
    </div>
  </div>
);

// RPA Probe Page
const ProbePage = ({ state, dispatch, baseUrl, setBaseUrl }: any) => {
  useEffect(() => {
    // 自动高亮提示
  }, []);
  
  return (
    <div className="relative w-full h-full">
      <div className="absolute inset-0 pointer-events-none z-50 border-4 border-magenta-500 opacity-50"></div>
      {/* Re-render game for the probe context */}
      <GamePage state={state} dispatch={dispatch} baseUrl={baseUrl} setBaseUrl={setBaseUrl} />
      
      {/* Probe Panel Overlay */}
      <div className="absolute right-0 top-16 bottom-0 w-80 bg-black/90 text-green-400 p-4 font-mono z-50 border-l border-green-500">
        <h1 className="text-xl font-bold border-b border-green-700 mb-4">RPA 探针 v1.0</h1>
        
        <div className="mb-4">
          <p>当前回合: {state.turn}</p>
          <p>最新错误: {state.errors_since_last[0]?.code || "无 (NONE)"}</p>
        </div>

        <button 
           className="w-full bg-magenta-600 text-white p-2 mb-4 hover:bg-magenta-500 border border-white"
           onClick={() => dispatch({type: 'SIMULATE_TURN'})}
        >
          模拟回合推进 (MOCK)
        </button>

        <div className="text-xs">
           <span className="text-magenta-500 font-bold">●</span> 关键 DOM ID 高亮已激活...
           <style>{`
             #TurnLabel, #TimerLabel, #SelectUnit, #SelectAction, #InputX, #InputY, #BtnAdd, #BtnSubmit, #QueueItem-1, #QueueItem-2, #LastErrorBox {
               outline: 3px solid #FF00FF !important;
               position: relative;
             }
             #TurnLabel::after { content: 'ID'; position: absolute; top:-10px; right:0; background: #f0f; color:white; font-size:8px; }
           `}</style>
        </div>
      </div>
    </div>
  );
};


// --- APP CONTAINER ---

export default function App() {
  const [state, setState] = useState<GameState>({ ...INITIAL_STATE, mockMode: true } as any);
  const [baseUrl, setBaseUrl] = useState(() => {
    try {
      const saved = window.localStorage.getItem('shadow_relay_baseUrl');
      if (saved) return saved;
    } catch {}
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  });
  const [token, setToken] = useState("");
  const [notification, setNotification] = useState<{message: string, type: string} | null>(null);
  const [aiStatus, setAiStatus] = useState<any>(null);

  useEffect(() => {
    try {
      window.localStorage.setItem('shadow_relay_baseUrl', baseUrl);
    } catch {}
  }, [baseUrl]);

  // 轮询AI状态
  useEffect(() => {
    if (state.mockMode || !state.match_id || !token) {
      setAiStatus(null);
      return;
    }

    const fetchAIStatus = async () => {
      try {
        const side = token.startsWith('blue') ? 'BLUE' : 'RED';
        const url = `${baseUrl}/api/ai_status?match_id=${state.match_id}&side=${side}&token=${token}`;
        const response = await fetch(url);
        if (response.ok) {
          const data = await response.json();
          setAiStatus(data);
        }
      } catch (e) {
        // 静默失败
        console.debug('Failed to fetch AI status:', e);
      }
    };

    // 立即获取一次
    fetchAIStatus();

    // 每2秒轮询一次
    const interval = setInterval(fetchAIStatus, 2000);
    return () => clearInterval(interval);
  }, [state.mockMode, state.match_id, token, baseUrl]);

  const showNotification = (message: string, type: string = 'info', duration: number = 3000) => {
    setNotification({ message, type });
    setTimeout(() => {
      setNotification(null);
    }, duration);
  };

  // 解析加入信息（支持从剪贴板粘贴的完整信息）
  const parseJoinInfo = (input: string): { match_id: string, side?: string, token?: string } => {
    if (!input || !input.trim()) {
      throw new Error('请输入对局 ID');
    }
    
    // 如果包含完整信息格式："对局ID: xxx 阵营: xxx 令牌: xxx"
    const matchIdMatch = input.match(/对局ID[：:]\s*(\w+)/i);
    const sideMatch = input.match(/阵营[：:]\s*(\w+)/i);
    const tokenMatch = input.match(/令牌[：:]\s*(\w+)/i);
    
    if (matchIdMatch) {
      const parsed: { match_id: string, side?: string, token?: string } = {
        match_id: matchIdMatch[1].trim()
      };
      if (sideMatch) {
        parsed.side = sideMatch[1].trim().toUpperCase();
      }
      if (tokenMatch) {
        parsed.token = tokenMatch[1].trim();
      }
      return parsed;
    }
    
    // 否则直接返回输入作为 match_id
    return { match_id: input.trim() };
  };

  const fetchLiveState = async (matchIdOverride?: string, tokenOverride?: string) => {
    const match_id = matchIdOverride ?? state.match_id;
    const tok = tokenOverride ?? token;
    if (!match_id || !tok) return null;

    const side = tok.startsWith('blue') ? 'BLUE' : 'RED';
    const url = `${baseUrl}/api/state?match_id=${match_id}&side=${side}&token=${tok}`;
    const response = await fetch(url);
    
    if (!response.ok) {
      const errorText = await response.text();
      let errorMsg = `获取状态失败 (${response.status})`;
      try {
        const errorData = JSON.parse(errorText);
        errorMsg = errorData.detail || errorMsg;
      } catch {
        errorMsg = errorText || errorMsg;
      }
      
      if (response.status === 404) {
        showNotification(`对局不存在: ${match_id}。请确认对局 ID 是否正确，或对局是否已过期。`, 'warning');
      } else if (response.status === 403) {
        showNotification(`Token 无效。请重新加入游戏。`, 'warning');
      } else {
        showNotification(errorMsg, 'warning');
      }
      throw new Error(errorMsg);
    }
    
    const data = await response.json();
    setState({ ...data, mockMode: false, baseUrl, token: tok } as any);
    
    // 同时获取AI状态
    if (!state.mockMode) {
      try {
        const aiUrl = `${baseUrl}/api/ai_status?match_id=${match_id}&side=${side}&token=${tok}`;
        const aiResponse = await fetch(aiUrl);
        if (aiResponse.ok) {
          const aiData = await aiResponse.json();
          setAiStatus(aiData);
        }
      } catch (e) {
        // 忽略AI状态获取失败
      }
    }
    
    return data;
  };

  // Reducer-like dispatcher
  const dispatch = async (action: { type: string, payload?: any }) => {
    if (action.type === 'SET_MODE') {
      setState(s => ({ ...s, mockMode: action.payload }));
    }
    if (action.type === 'SET_MATCH') {
      setState(s => ({ ...s, match_id: action.payload }));
    }
    if (action.type === 'CREATE_MATCH') {
      // Create new match via API
      try {
        const response = await fetch(`${baseUrl}/match/create?seed=12345`, { method: 'POST' });
        const data = await response.json();
        const newToken = data.blue_token;
        setToken(newToken);
        setState(s => ({ ...s, match_id: data.match_id, seed: data.seed, mockMode: false } as any));
        showNotification(`比赛已创建! ID: ${data.match_id}`, 'success');
        // Fetch initial state (use freshly received token; avoid stale state)
        await fetchLiveState(data.match_id, newToken);
      } catch (e) {
        showNotification(`创建比赛失败: ${e}`, 'warning');
      }
    }
    if (action.type === 'JOIN_MATCH') {
      // Join existing match
      try {
        // 解析输入，支持完整信息格式
        const joinInfo = parseJoinInfo(state.match_id);
        const actualMatchId = joinInfo.match_id;
        
        // 如果解析到的是 token（以 blue_ 或 red_ 开头），提取真正的 match_id
        let cleanMatchId = actualMatchId;
        if (actualMatchId.startsWith('blue_') || actualMatchId.startsWith('red_')) {
          cleanMatchId = actualMatchId.substring(actualMatchId.indexOf('_') + 1);
        }
        
        const requestedSide = joinInfo.side || 'BLUE'; // 默认 BLUE（因为通常 AI 是 RED）
        
        // 如果提供了 token，直接使用（用于快速加入）
        if (joinInfo.token) {
          setToken(joinInfo.token);
          const side = joinInfo.token.startsWith('blue') ? 'BLUE' : 'RED';
          setState(s => ({ ...s, match_id: cleanMatchId, mockMode: false } as any));
          showNotification(`成功加入比赛! 您是${side === 'BLUE' ? '蓝色' : '红色'}阵营`, 'success');
          // 延迟一下再获取状态，确保状态已更新
          setTimeout(async () => {
            try {
              await fetchLiveState(cleanMatchId, joinInfo.token);
            } catch (e) {
              console.error('获取初始状态失败:', e);
            }
          }, 100);
          return;
        }
        
        // 否则调用 API 加入
        const response = await fetch(`${baseUrl}/match/join?match_id=${cleanMatchId}&side=${requestedSide}`, { method: 'POST' });
        
        if (!response.ok) {
          const errorText = await response.text();
          let errorMsg = `加入失败 (${response.status})`;
          try {
            const errorData = JSON.parse(errorText);
            errorMsg = errorData.detail || errorMsg;
          } catch {
            errorMsg = errorText || errorMsg;
          }
          if (response.status === 404) {
            errorMsg = `对局不存在: ${cleanMatchId}。请确认对局 ID 是否正确。`;
          }
          throw new Error(errorMsg);
        }
        
        const data = await response.json();
        
        // 根据返回的 token 类型判断阵营
        let newToken: string;
        let actualSide: string;
        if (data.red_token) {
          newToken = data.red_token;
          actualSide = 'RED';
        } else if (data.blue_token) {
          newToken = data.blue_token;
          actualSide = 'BLUE';
        } else {
          throw new Error('未收到有效的 token');
        }
        
        setToken(newToken);
        setState(s => ({ ...s, match_id: cleanMatchId, mockMode: false } as any));
        showNotification(`成功加入比赛! 您是${actualSide === 'BLUE' ? '蓝色' : '红色'}阵营`, 'success');
        // 延迟一下再获取状态，确保状态已更新
        setTimeout(async () => {
          try {
            await fetchLiveState(cleanMatchId, newToken);
          } catch (e) {
            console.error('获取初始状态失败:', e);
          }
        }, 100);
      } catch (e: any) {
        showNotification(`加入失败: ${e.message || e}`, 'warning');
      }
    }
    if (action.type === 'FETCH_STATE') {
      try {
        await fetchLiveState();
      } catch (e) {
        console.error("Failed to fetch state:", e);
      }
    }
    if (action.type === 'SUBMIT_TURN') {
      const actions = action.payload;
      showNotification('正在提交指令...', 'info', 1000);
      
      if (state.mockMode) {
        // Run local engine
        const oldTurn = state.turn;
        const newState = processMockTurn(state, actions);
        setState({ ...newState, mockMode: true } as any); // Preserve mock flag
        
        if (newState.turn > oldTurn) {
          setTimeout(() => showNotification(`下一回合开始 (第 ${newState.turn} 回合)`, 'start'), 500);
        }
      } else {
        // Live mode - submit to server
        try {
          if (!token) {
            throw new Error('未设置 token，请先加入游戏');
          }
          if (!state.match_id) {
            throw new Error('未设置 match_id，请先加入游戏');
          }
          const side = token.startsWith('blue') ? 'BLUE' : 'RED';
          const url = `${baseUrl}/api/action?match_id=${state.match_id}&side=${side}&token=${token}`;
          const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(actions)
          });
          const result = await response.json();
          console.log("Action submitted:", result);
          
          if (result.accepted) {
            showNotification('回合准备完成，等待对方...', 'ready', 3000);
          } else {
            showNotification('指令被拒绝: ' + (result.errors?.[0]?.code || '未知错误'), 'warning', 3000);
          }

          // Poll until next turn is resolved (both sides submitted) so interactions are reflected.
          const oldTurn = state.turn;
          for (let i = 0; i < 20; i++) {
            await new Promise(r => setTimeout(r, 400));
            const data = await fetchLiveState();
            if (data && data.turn > oldTurn) {
              showNotification(`下一回合开始 (第 ${data.turn} 回合)`, 'start');
              break;
            }
          }
        } catch (e) {
          showNotification(`提交失败: ${e}`, 'warning');
        }
      }
    }
    if (action.type === 'SIMULATE_TURN') {
       // Auto-wait for all units to push turn
       const oldTurn = state.turn;
       const newState = processMockTurn(state, []);
       setState({ ...newState, mockMode: true } as any);
       if (newState.turn > oldTurn) {
         showNotification(`下一回合开始 (第 ${newState.turn} 回合)`, 'start');
       }
    }
  };

  return (
    <HashRouter>
      <NotificationPopup notification={notification} onClose={() => setNotification(null)} />
      <Routes>
        <Route path="/" element={<GamePage state={state} dispatch={dispatch} baseUrl={baseUrl} setBaseUrl={setBaseUrl} aiStatus={aiStatus} />} />
        <Route path="/rpa" element={<RpaPage />} />
        <Route path="/replay" element={<div className="text-white p-10">回放功能开发中...</div>} />
        <Route path="/probe" element={<ProbePage state={state} dispatch={dispatch} baseUrl={baseUrl} setBaseUrl={setBaseUrl} />} />
      </Routes>
    </HashRouter>
  );
}

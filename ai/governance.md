# Governance — Shadow Relay

## 红线（禁止破坏）
1) 确定性：同 seed + 同动作输入序列 => 结果完全一致（state_hash一致）
2) 协议兼容：
   - /api/state 与 /api/action 字段删改必须版本化（新增字段允许）
   - replay JSONL 字段不随意变更（新增允许）
3) RPA 稳定性：
   - frontend 的关键 DOM id 永久稳定（不得改名/不得动态生成）
   - UI 采用固定布局，不得响应式重排导致控件漂移

## 前端关键 DOM id（必须保持）
Top: TurnLabel, TimerLabel, ModeToggle, BaseUrlInput, MatchIdInput, JoinBtn, CreateBtn
Controls: SelectUnit, SelectAction, InputX, InputY, TargetUnitId, BtnAdd, BtnClear, BtnSubmit
Output: QueueItem-1..N, LastErrorBox
Grid: cell-x-y（例如 cell-6-6）

## 结算规则变更（慎改）
- 冲突/同格移动/换位规则、结算顺序、Fog裁剪规则 属于"黄色区"，改动需提案并写 dev_log
- 任何引入随机战斗判定属于"红区"，禁止

## dev_log 触发条件（满足任一必须追加）
- 修改文件数 ≥ 3
- 影响核心流程/数据结构/对外接口
- 引入/移除关键依赖
- 修改本治理/规则/套件


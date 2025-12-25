# World Model — Shadow Relay (v0.2 design)

> 目标：LAN 1v1 回合制策略；确定性结算；AI/RPA 都只用 HTTP。保持 DOM id 与协议向后兼容（字段只增不删）。

## 1) 系统角色
- Backend：房间、回合、动作收集、确定性结算、Fog 裁剪、JSONL 落盘。
- Frontend：人类/RPA 操作界面（固定 DOM id，不改动），Live 只调 HTTP。
- AI Agent：仅 HTTP（/api/state 拉取可见信息；/api/action 提交动作）。

## 2) 不变量
- Determinism：同 seed + 同动作序列 => apply_turn 输出一致，state_hash 一致。
- Visibility：/api/state 仅返回本方可见（Fog 裁剪 + last_seen_turn）。
- Replay：JSONL 包含双方可见快照、动作、事件、hash，能复盘因果。
- 协议兼容：字段只能新增，禁止修改/删除；DOM id 不变。

## 3) 协议约定
### /api/state (GET)
Query: match_id, side, token  
Return:
- match_id, seed, turn, phase, time_left_ms
- self: {vp, res, base:{hp,maxHp,pos}, units:[{id,type,hp,maxHp,pos,carrying,cooldowns?}]}
- map_view: 13x13 裁剪格 (vis: visible|memory|unknown, terrain, last_seen_turn, unit?, relic?, smoke_turns_left?, resourceAmount?)
- public: {beacon:{owner,hold_streak}, relic:{cooldown, pos_if_visible?}}
- errors_since_last: [{code,msg,unit_id?}]
- rule_hash, state_hash

### /api/action (POST)
Body: {turn, actions:[{unit_id,type,target?}]}  
Return: {accepted, server_turn, errors:[{unit_id, code}]}

### /match/create (POST)
Query: seed?
Return: {match_id, seed, blue_token}

### /match/join (POST)
Query: match_id, side?=RED|BLUE|SPECTATOR, new_token?=0|1  
Return:
- side=RED  -> {red_token}
- side=BLUE -> {blue_token}
- side=SPECTATOR -> {spectator_token}

说明：
- 为兼容旧行为：`side=RED|BLUE` 且不传 `new_token` 时，返回该阵营的“队长 token”（固定值）。
- 需要同阵营多人同时登录（多端查看/共享操作）时，传 `new_token=1` 获取额外 token。
- 观战 token 仅允许调用 `/api/state`（需指定 side=BLUE/RED 获取对应 Fog 裁剪视角），禁止 `/api/action`。

### /match/list (GET)
Return: {matches:[{match_id, seed, created_at_ms, blue_tokens, red_tokens, spectators}]}

## 4) 回合结算顺序（固定）
1. 校验动作（非法 => WAIT；死单位/重复指令拒绝）
2. MOVE（含碰撞/占格处理，不能穿墙/叠单位）
3. PICKUP / DROP / DELIVER（遗物与基地交互，携带惩罚见下）
4. ATTACK（含攻击基地；携遗物者不能 ATTACK）
5. GATHER（资源采集）
6. 战术动作：PING / USE_SMOKE / USE_REPAIR（资源消耗见下）
7. Beacon 计分（streak>=2 => +6 VP）
8. 遗物重生、被动资源 +1
9. 胜负判定：基地 HP≤0 或 VP≥100 或 MAX_TURNS 结束

## 5) 战术与胜负压力
- 基地摧毁：基地 hp 降到 0 立即失败（新增胜负路线）。
- 遗物携带惩罚：携带者不能 ATTACK，视野 -2，若被击杀则遗物掉落原地。
- 三类战术动作（确定性、消耗 res，不引入随机）：
  - PING：cost 1 res，指定任意格，回合内及下一回合对己方强制可见（含周围曼哈顿 1 共 5 格），用于破烟/侦察。
  - USE_SMOKE：cost 2 res，放置于相邻格，持续 2 回合。烟雾格对敌方视野不可见，敌方不能对不可见格 ATTACK。
  - USE_REPAIR：cost 2 res，修理相邻己方单位/基地 +10 hp（不超上限），目标获得 2 回合 repair 冷却。

## 6) 资源与生产/升级
- 被动收入：每回合 +1 res。
- GATHER：资源格 +2 res 并消耗该格储量。
- 生产/升级：在基地提交 PRODUCTION 指令（新增 action type，前端 SelectAction 扩展即可，不改 DOM）。示例：
  - 生产单位：支付 cost，在基地周围空格生成对应兵种（无空格则失败）。
  - 升级：支付升级 cost，提升当前单位一项属性（hp、atk、vision、move 二选一），同单位同回合仅 1 次。
- 地图资源：13x13 内可增加资源点数量，采空即失效。

## 7) 兵种设计（默认表，可扩展）
| 兵种 | 角色 | HP | ATK | 视野 | 移动 | 特性 | Cost | 升级方向 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Scout | 侦查 | 30 | 10 | 5 | 1 | 携 relic 视野 -2 | 4 res | 视野+1 / 移动+1 |
| Raider | 进攻 | 50 | 15 | 3 | 1 | 标准输出 | 6 res | 攻击+5 / HP+10 |
| Guardian | 防守 | 70 | 12 | 3 | 1 | 受攻击-3 伤害 | 7 res | HP+10 / 视野+1 |
| Engineer | 生产 | 40 | 8 | 3 | 1 | GATHER +2 额外 res；USE_REPAIR cost -1 | 6 res | 采集+1 / 修理+5 |

说明：属性为规则口径，实际实现可表驱动。携遗物惩罚对所有兵种适用。

## 8) 胜利条件
- 立即胜利：摧毁敌基地（HP≤0）或 VP≥100。
- 回合封顶：MAX_TURNS 后高 VP 者胜，否则平局。

## 9) 数据落盘（JSONL）
- 每回合每阵营一行：match_id, seed, turn, side, visible_state, submitted_actions, resolved_events, scores, hashes。
- 新增事件示例：SMOKE_PLACED, SMOKE_EXPIRED, PING_REVEAL, REPAIR_APPLIED, RELIC_DROPPED, BASE_DAMAGED。

## 10) 前后端对接
- Live：前端只调 /api/state 与 /api/action；DOM id 不变，SelectAction 新增枚举（PING/USE_SMOKE/USE_REPAIR/PRODUCTION）。
- Mock：允许前端保留，便于演示与离线调试。

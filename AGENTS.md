# AGENTS.md — Shadow Relay（LAN 回合制对战）

## Goal
- LAN 开房/加入的 1v1 回合制策略对战（确定性结算 + seed 复现）
- 双操控通道：
  - AI Agent（先生）：HTTP API (/api/state + /api/action) 实时推演并提交动作
  - RPA Bot（同事）：通过 Web UI 固定 DOM id 操作动作面板并提交回合
- 全程 JSONL 复盘：含 seed、动作、结算事件、双方可见快照（Fog 裁剪）

## Definition of Done
1) 后端在 LAN 可启动：房间 create/join，能完整跑完一局（≤30回合）
2) 前端（现有）切到 Live 模式可对接后端：回合号/计时/提交动作正常
3) AI Agent 仅靠 HTTP 即可稳定对战
4) 产出 replay JSONL，可在前端 replay.html 播放（至少基础回放）

## Files & Purpose（固定套件，禁止扩写碎片文档）
- ai/meta.yml：状态快照
- ai/world_model.md：架构世界模型与协议
- ai/governance.md：治理红线与变更规则
- ai/dev_log.jsonl：变更日志（满足触发条件必须追加）
- ai/tech_choices.yml：选型账本
- .cursor/rules/lulu-agent.mdc：Cursor 强制规则

## Commands（Windows）
- python -m venv .venv
- .\.venv\Scripts\activate
- pip install -r backend\requirements.txt
- python -m backend.app.main
- pytest -q

## Non-goals（本轮不做）
- 实时帧同步、复杂物理/命中率随机、多人/大单位海、地图编辑器、强反作弊

## Working Rules for Agents
- 非微小改动前：必须先读 ai/meta.yml / ai/world_model.md / ai/governance.md
- 不变量优先级：确定性（seed复现） > 协议兼容（API/日志） > UI稳定（DOM id）
- 禁止新增 *_summary.md / *_notes.md 等碎片文件
- 满足 dev_log 触发条件：必须追加 ai/dev_log.jsonl


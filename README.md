# Shadow Relay v0.1

局域网 1v1 回合制策略对战游戏

## 项目结构

```
shadow-relay/
├── AGENTS.md              # AI 入口协议
├── ai/                    # AI 配置与治理
│   ├── meta.yml
│   ├── world_model.md
│   ├── governance.md
│   ├── dev_log.jsonl
│   └── tech_choices.yml
├── .cursor/
│   └── rules/
│       └── lulu-agent.mdc
├── frontend/              # 前端 RPA UI
│   ├── App.tsx
│   ├── engine.ts
│   ├── types.ts
│   └── ...
└── backend/               # 后端 API 与引擎
    ├── app/
    │   ├── main.py
    │   ├── api/
    │   └── game/
    └── requirements.txt
```

## 快速开始

### 后端

```bash
python -m venv .venv
.\.venv\Scripts\activate  # Windows
pip install -r backend\requirements.txt
python -m backend.app.main
```

后端将在 `http://0.0.0.0:8000` 启动

### 前端

```bash
cd frontend
npm install
npm run dev
```

前端将在 `http://localhost:3000` 启动

## 配置

- 复制 `config/.env.example` 为 `config/.env.local` 可覆盖后端 HOST/PORT 及 Codex 相关配置
- 复制 `frontend/.env.example` 为 `frontend/.env.local`（如需提供 `GEMINI_API_KEY` 等前端密钥）
- `.gitignore` 已过滤所有本地环境文件，避免将密钥与日志提交到仓库

### 局域网访问与多人（多端）
- 用其他电脑访问时：打开 `http://<前端所在机器IP>:3000/`
- Live 模式默认后端地址会跟随当前访问主机（`http://<当前主机>:8000`），也可在顶部 `BaseUrlInput` 手动改成 `http://<后端机器IP>:8000`
- 多端加入同一对局：`POST /match/join?match_id=<id>&side=BLUE|RED&new_token=1`（不带 `new_token` 默认返回队长 token，兼容旧行为）
- 观战：`POST /match/join?match_id=<id>&side=SPECTATOR` 获取观战 token（仅允许 `/api/state`）
- 房间发现：`GET /match/list`

## 核心特性

- **双操控通道**：AI Agent（HTTP API）与 RPA Bot（Web UI）
- **确定性结算**：同 seed + 同动作序列 = 同一结果
- **Fog of War**：按阵营裁剪的可见状态
- **JSONL 复盘**：完整回合记录与回放
- **回合制对战**：无时间限制，双方提交后自动结算
- **点击式操作**：直观的地图点击交互，无需手动输入坐标
- **坐标系统**：类似国际象棋的 A-M / 1-13 坐标标注

## 当前状态 (v0.1)

✅ **已完成**：
- 后端游戏引擎与 API（创建/加入/状态/动作）
- Fog of War 视野计算与初始化
- JSONL 回放日志
- 前端 Mock 模式与 Live 模式
- RPA 固定 DOM id
- 回合制模式（移除倒计时）
- 点击式单位操作系统
- 棋盘坐标标注（A-M / 1-13）
- 单位可见性增强（ID 徽章 + 边框高亮）
- 实时指令队列显示

🚧 **待完成**：
- 回放 UI 界面
- 单位死亡移除
- 更多单位类型和动作
- 性能优化

## 测试

### 快速测试

1. 启动后端：`python -m backend.app.main`
2. 打开浏览器访问 `test_api.html` 测试 API
3. 启动前端：`cd frontend && npm run dev`
4. 在前端切换 Live 模式进行对战
5. 运行单测：`pytest -q`

## 使用指南

### 人类玩家（Web UI / RPA）

1. 启动后端与前端（见“快速开始”）
2. 前端切到 Live 模式（取消 MOCK）
3. 必要时在 `BaseUrlInput` 填入后端地址（LAN：`http://<后端机器IP>:8000`）
4. 通过“创建/加入”进入对局，右侧面板构建动作并提交回合

### Codex CLI（AI Agent）

- 一键开局并自动拉起 AI：`POST /match/create_with_codex?codex_side=RED|BLUE&auto_start=true`
- 手动拉起 AI：`start_codex_bot.bat <match_id> <side> <token>`（或 `start_codex_bot.sh`）
- 集成自检脚本：`python test_codex_cli.py`

## 关键文档（保留）

- `ai/world_model.md`：协议与世界模型（API/回放/不变量）
- `ai/governance.md`：治理红线（确定性/协议兼容/DOM id）
- `ai/meta.yml`：项目状态快照
- `ai/dev_log.jsonl`：变更日志（JSONL）
- `backend/rules/game_rules.md`：给 AI 的规则文本（提示词输入）

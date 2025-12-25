# 🚀 快速开始 - Codex AI 对战

## 方式一：使用 GUI 启动器（推荐）

### 1. 启动后端

打开一个终端：

```powershell
python -m backend.app.main
```

后端将在 `http://localhost:8000` 启动。

### 2. 启动 GUI 控制台

打开另一个终端：

```powershell
python codex_gui.py
```

会弹出一个图形界面窗口。

### 3. 在 GUI 中操作

1. **创建 AI 对局**
   - 选择 AI 阵营（RED 或 BLUE）
   - 点击"创建 AI 对局"按钮
   - 记下显示的对局 ID 和人类令牌

2. **启动 Codex Bot**
   - 点击"启动 Codex Bot"按钮
   - Codex 开始自动对战

3. **查看实时活动**
   - 在日志区域实时查看 Codex 的决策过程
   - 每回合的决策会自动显示
   - 包括：状态分析、动作生成、Codex 响应等

4. **加入游戏**
   - 打开浏览器访问前端（如 `http://localhost:3000`）
   - 切换到 Live 模式
   - 输入对局 ID 和人类令牌
   - 开始对战！

---

## 方式二：命令行启动

### 1. 创建对局

```powershell
python -c "import requests; r = requests.post('http://localhost:8000/match/create_with_codex?codex_side=RED'); print(r.json())"
```

### 2. 启动 Codex Bot

```powershell
python -m backend.codex_client.cli --match-id <对局ID> --side RED --token <令牌> --verbose
```

---

## 📊 查看 Codex 决策

### GUI 中查看

- **实时日志**：GUI 窗口的日志区域实时显示所有活动
- **决策详情**：每回合自动解析并显示决策 JSON

### 日志文件中查看

决策日志保存在 `logs/codex_decisions/`：

```powershell
# 查看最新的决策日志
Get-ChildItem logs\codex_decisions | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content
```

每个 JSON 文件包含：
- `prompt` - 发送给 Codex 的完整 prompt
- `codex_response` - Codex 的原始响应
- `actions` - 解析后的动作列表
- `state_summary` - 当时的战场状态

---

## 🎮 GUI 功能说明

### 对局控制面板

- **后端地址**：可修改后端 API 地址（默认 localhost:8000）
- **AI 阵营**：选择 AI 是 RED 还是 BLUE
- **创建 AI 对局**：一键创建新对局
- **启动/停止 Codex Bot**：控制 AI 运行

### 对局信息面板

- **对局 ID**：当前对局的 ID
- **人类令牌**：用于前端加入的令牌
- **复制令牌**：一键复制到剪贴板

### 日志区域

- **实时显示**：Codex 的所有输出和决策
- **自动解析**：决策日志文件自动解析并显示
- **清空/保存**：管理日志内容

---

## ⚠️ 常见问题

### Q: GUI 启动失败？

**检查**：
1. Python 是否安装了 tkinter：`python -c "import tkinter"`
2. 如果没有，Windows 下通常已内置，Linux 可能需要安装：`sudo apt-get install python3-tk`

### Q: 无法连接到后端？

**检查**：
1. 后端是否已启动
2. 后端地址是否正确（默认 localhost:8000）
3. 防火墙是否阻止连接

### Q: Codex Bot 没有输出？

**检查**：
1. Codex CLI 是否可用：`codex --help`
2. 查看 GUI 日志区域的错误信息
3. 检查后端日志

### Q: 如何查看完整的 Codex prompt？

在 GUI 中：
1. 等待决策日志文件生成
2. 打开 `logs/codex_decisions/turn_XXX_codex.json`
3. 查看 `prompt` 字段

---

## 🎯 完整流程示例

```powershell
# 终端 1：启动后端
python -m backend.app.main

# 终端 2：启动 GUI
python codex_gui.py

# 在 GUI 中：
# 1. 点击"创建 AI 对局"
# 2. 点击"启动 Codex Bot"
# 3. 复制对局 ID 和令牌

# 浏览器：
# 1. 访问前端
# 2. 输入对局 ID 和令牌
# 3. 开始对战！

# 在 GUI 中实时查看 Codex 的决策过程
```

---

**版本**：v0.1  
**更新日期**：2025-12-24


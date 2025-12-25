@echo off
REM Codex GUI 启动脚本

echo ========================================
echo Shadow Relay - Codex GUI 启动器
echo ========================================

REM 激活虚拟环境（如果存在）
if exist .venv\Scripts\activate.bat (
    echo 激活虚拟环境...
    call .venv\Scripts\activate.bat
) else (
    echo 警告: 未找到虚拟环境
)

REM 检查依赖
echo.
echo 检查依赖...
python -c "import requests" 2>nul
if errorlevel 1 (
    echo 错误: 缺少 requests 模块
    echo 正在安装依赖...
    pip install -r backend\requirements.txt
)

python -c "import tkinter" 2>nul
if errorlevel 1 (
    echo 错误: 缺少 tkinter 模块
    echo 请安装 Python 的 tkinter 支持
    pause
    exit /b 1
)

echo.
echo 启动 GUI...
echo.

REM 启动 GUI
python codex_gui.py

pause


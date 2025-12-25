@echo off
REM 快速启动 Codex Bot 的批处理脚本
REM 使用方法：start_codex_bot.bat [MATCH_ID] [SIDE] [TOKEN]

echo ========================================
echo Shadow Relay - Codex Bot 启动脚本
echo ========================================

REM 激活虚拟环境（如果存在）
if exist .venv\Scripts\activate.bat (
    echo 激活虚拟环境...
    call .venv\Scripts\activate.bat
) else (
    echo 警告: 未找到虚拟环境
)

REM 检查参数
if "%~1"=="" (
    echo.
    echo 错误: 缺少参数
    echo.
    echo 使用方法:
    echo   start_codex_bot.bat [MATCH_ID] [SIDE] [TOKEN]
    echo.
    echo 示例:
    echo   start_codex_bot.bat a1b2c3d4 RED red_a1b2c3d4
    echo.
    pause
    exit /b 1
)

set MATCH_ID=%~1
set SIDE=%~2
set TOKEN=%~3

if "%SIDE%"=="" set SIDE=RED
if "%TOKEN%"=="" set TOKEN=red_%MATCH_ID%

echo.
echo 配置信息:
echo   对局 ID: %MATCH_ID%
echo   阵营: %SIDE%
echo   Token: %TOKEN%
echo   模型: gpt-5.2-medium
echo   后端: http://localhost:8000
echo.
echo 启动中...
echo.

REM 启动 Codex CLI
python -m backend.codex_client.cli ^
  --match-id %MATCH_ID% ^
  --side %SIDE% ^
  --token %TOKEN% ^
  --model gpt-5.2-medium ^
  --timeout 30 ^
  --max-tokens 1000 ^
  --temperature 0.3 ^
  --max-retries 2 ^
  --verbose

echo.
echo Codex Bot 已停止
pause


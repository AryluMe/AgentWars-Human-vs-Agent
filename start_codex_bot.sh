#!/bin/bash
# 快速启动 Codex Bot 的脚本
# 使用方法：./start_codex_bot.sh [MATCH_ID] [SIDE] [TOKEN]

echo "========================================"
echo "Shadow Relay - Codex Bot 启动脚本"
echo "========================================"

# 激活虚拟环境（如果存在）
if [ -f .venv/bin/activate ]; then
    echo "激活虚拟环境..."
    source .venv/bin/activate
else
    echo "警告: 未找到虚拟环境"
fi

# 检查参数
if [ -z "$1" ]; then
    echo ""
    echo "错误: 缺少参数"
    echo ""
    echo "使用方法:"
    echo "  ./start_codex_bot.sh [MATCH_ID] [SIDE] [TOKEN]"
    echo ""
    echo "示例:"
    echo "  ./start_codex_bot.sh a1b2c3d4 RED red_a1b2c3d4"
    echo ""
    exit 1
fi

MATCH_ID=$1
SIDE=${2:-RED}
TOKEN=${3:-red_$MATCH_ID}

echo ""
echo "配置信息:"
echo "  对局 ID: $MATCH_ID"
echo "  阵营: $SIDE"
echo "  Token: $TOKEN"
echo "  模型: gpt-5.2-medium"
echo "  后端: http://localhost:8000"
echo ""
echo "启动中..."
echo ""

# 启动 Codex CLI
python -m backend.codex_client.cli \
  --match-id "$MATCH_ID" \
  --side "$SIDE" \
  --token "$TOKEN" \
  --model gpt-5.2-medium \
  --timeout 30 \
  --max-tokens 1000 \
  --temperature 0.3 \
  --max-retries 2 \
  --verbose

echo ""
echo "Codex Bot 已停止"


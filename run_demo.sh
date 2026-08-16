#!/usr/bin/env bash
# OpsPilot Zero 一键运行脚本
#
# 用法：
#   ./run_demo.sh                 # 依次跑两个事故场景（本地 mock 模式，零依赖）
#   ./run_demo.sh --json          # 以 JSON 输出
#   ./run_demo.sh --server        # 启动 HTTP 工具网关（供 AgentTeams Docker 场景用）
#
# 环境变量（可选）：
#   OPSPILOT_LLM_MODE=mock|openai   默认 mock
#   OPSPILOT_LLM_BASE_URL=...        openai 模式必填
#   OPSPILOT_LLM_API_KEY=...         openai 模式必填
#   OPSPILOT_LLM_MODEL=deepseek-chat
#   OPSPILOT_TOOL_BACKEND=local|http 默认 local
#   OPSPILOT_TOOL_BASE_URL=...        http 模式

set -euo pipefail

# 定位项目根目录（本脚本所在目录）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=============================================="
echo "  OpsPilot Zero 多 Agent 事故处置引擎"
echo "  LLM 模式: ${OPSPILOT_LLM_MODE:-mock}"
echo "  工具后端: ${OPSPILOT_TOOL_BACKEND:-local}"
echo "=============================================="
echo ""

# 检查 python
if ! command -v python3 >/dev/null 2>&1; then
  echo "错误: 未找到 python3"
  exit 1
fi

# 处理参数
JSON_FLAG=""
SERVER_MODE=0
for arg in "$@"; do
  case "$arg" in
    --json) JSON_FLAG="--json" ;;
    --server) SERVER_MODE=1 ;;
  esac
done

if [ "$SERVER_MODE" = "1" ]; then
  echo "启动 HTTP 工具网关 (0.0.0.0:18089)..."
  exec python3 tools/mock_tool_server.py --host 0.0.0.0 --port 18089
fi

# 依次运行两个事故场景
echo ">>> 事故 1: INC-1001 (db_pool_exhausted)"
python3 engine/main.py --scenario db_pool_exhausted --incident INC-1001 $JSON_FLAG
echo ""

echo ">>> 事故 2: INC-1002 (slow_sql_degradation)"
python3 engine/main.py --scenario slow_sql_degradation --incident INC-1002 $JSON_FLAG
echo ""

echo "=============================================="
echo "  运行完成。"
echo "  - 单场景运行: python3 engine/main.py --scenario <id>"
echo "  - 列出场景:   python3 engine/main.py --list-scenarios"
echo "  - 接真实LLM:  OPSPILOT_LLM_MODE=openai \\"
echo "                  OPSPILOT_LLM_BASE_URL=... \\"
echo "                  OPSPILOT_LLM_API_KEY=... \\"
echo "                  python3 engine/main.py --scenario db_pool_exhausted"
echo "=============================================="

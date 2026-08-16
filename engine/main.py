# -*- coding: utf-8 -*-
"""OpsPilot Zero 引擎 CLI 入口。

用法：
  python3 engine/main.py --scenario db_pool_exhausted --incident INC-1001 [--json]

环境变量：
  OPSPILOT_LLM_MODE=mock|openai        （默认 mock，零依赖）
  OPSPILOT_LLM_BASE_URL=...            （openai 模式必填）
  OPSPILOT_LLM_API_KEY=...             （openai 模式必填）
  OPSPILOT_LLM_MODEL=deepseek-chat
  OPSPILOT_TOOL_BACKEND=local|http     （默认 local）
  OPSPILOT_TOOL_BASE_URL=...           （http 模式）
"""
from __future__ import annotations

import argparse
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from llm import build_llm  # noqa: E402
from orchestrator import run_incident  # noqa: E402
from tools_client import build_tools_client  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="OpsPilot Zero 多 Agent 事故处置引擎")
    parser.add_argument("--scenario", default=None, help="场景 ID，如 db_pool_exhausted")
    parser.add_argument("--incident", default="INC-????", help="事故 ID")
    parser.add_argument("--description", default="", help="故障现象描述")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出完整报告")
    parser.add_argument("--list-scenarios", action="store_true", help="列出所有可用场景")
    args = parser.parse_args()

    if args.list_scenarios:
        from mock_tools import list_scenarios  # noqa: PLC0415
        print("可用场景:")
        for s in list_scenarios():
            print(f"  - {s}")
        return 0

    if not args.scenario:
        parser.error("需要 --scenario，或用 --list-scenarios 查看场景")

    tools = build_tools_client()
    llm = build_llm()

    incident = {
        "incident_id": args.incident,
        "scenario_id": args.scenario,
        "description": args.description,
    }

    report = run_incident(incident, tools, llm)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_human(report)
    return 0


def _print_human(report: dict) -> None:
    fr = report["final_report"]
    print("=" * 60)
    print(f"事故报告：{report['incident_id']}  (场景 {report['scenario_id']})")
    print("=" * 60)
    for key in ["影响范围", "严重等级", "根因结论", "置信度", "恢复状态"]:
        val = fr.get(key)
        if isinstance(val, list):
            val = ", ".join(str(v) for v in val)
        print(f"  {key}: {val}")
    print("-" * 60)
    print("  关键证据:")
    for e in fr.get("关键证据", []):
        print(f"    - {e}")
    print("  自动执行动作:", ", ".join(fr.get("自动执行动作", [])) or "无")
    print("  审批动作:", ", ".join(fr.get("审批动作", [])) or "无")
    print("  复盘要点:")
    for p in fr.get("复盘要点", []):
        print(f"    - {p}")
    print("-" * 60)
    print("  总结:", fr.get("summary", ""))
    print("=" * 60)


if __name__ == "__main__":
    raise SystemExit(main())

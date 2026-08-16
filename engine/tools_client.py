# -*- coding: utf-8 -*-
"""工具客户端：统一封装对外部工具（监控/日志/Trace/配置/数据库/探针/工单/Runbook）的调用。

支持两种后端：
  1. `local` —— 直接 import 本地 mock_tools（进程内，无需启动网关）
  2. `http`  —— 通过 HTTP mock 工具网关调用（对应 AgentTeams Docker 场景）

通过环境变量 OPSPILOT_TOOL_BACKEND=local|http 选择。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from typing import Any, Dict

# 把 tools 目录加入 import 路径，以便 local 模式 import mock_tools
_HERE = os.path.dirname(os.path.abspath(__file__))
_TOOLS_DIR = os.path.join(os.path.dirname(_HERE), "tools")
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)


class ToolError(RuntimeError):
    pass


class BaseToolsClient:
    def call(self, scenario_id: str, tool_call: str, payload: Dict[str, Any]) -> Any:
        raise NotImplementedError


class LocalToolsClient(BaseToolsClient):
    """进程内直接调用 mock_tools，零网络依赖。"""

    def __init__(self):
        from mock_tools import LocalMockTools  # noqa: PLC0415
        self._states: Dict[str, LocalMockTools] = {}

    def _state(self, scenario_id: str):
        if scenario_id not in self._states:
            from mock_tools import LocalMockTools  # noqa: PLC0415
            self._states[scenario_id] = LocalMockTools(scenario_id)
        return self._states[scenario_id]

    def call(self, scenario_id: str, tool_call: str, payload: Dict[str, Any]) -> Any:
        state = self._state(scenario_id)
        dispatch = {
            "mock_ticket.get_customer_complaint": state.get_customer_complaint,
            "mock_monitoring.list_alerts": state.list_alerts,
            "mock_monitoring.query_metrics": lambda: state.query_metrics(payload.get("phase", "before")),
            "mock_logs.search_logs": lambda: state.search_logs(payload.get("keyword")),
            "mock_traces.query_traces": lambda: state.query_traces(payload.get("endpoint")),
            "mock_config.list_changes": state.list_config_changes,
            "mock_database.list_slow_queries": state.list_slow_queries,
            "mock_runbook.search": lambda: state.search_runbooks(payload.get("query")),
            "mock_config.rollback_config": lambda: state.rollback_config(payload.get("action", payload)),
            "mock_database.enable_read_cache": lambda: state.enable_read_cache(payload["endpoint"]),
            "mock_database.create_index_plan": lambda: state.create_index_plan(payload.get("slow_query", payload)),
            "mock_ticket.create_approval_task": lambda: state.create_approval_task(payload["title"], payload.get("details", {})),
            "mock_probe.check_endpoint": lambda: state.check_endpoint(payload["endpoint"]),
        }
        if tool_call not in dispatch:
            raise ToolError(f"unknown tool call '{tool_call}'")
        return dispatch[tool_call]()


class HttpToolsClient(BaseToolsClient):
    """通过 HTTP mock 工具网关调用。"""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def call(self, scenario_id: str, tool_call: str, payload: Dict[str, Any]) -> Any:
        url = f"{self.base_url}/tools/{scenario_id}/{tool_call}"
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise ToolError(f"HTTP tool call failed ({url}): {exc}") from exc
        if not data.get("ok"):
            raise ToolError(f"tool error: {data.get('error')}")
        return data.get("result")


def build_tools_client() -> BaseToolsClient:
    backend = os.environ.get("OPSPILOT_TOOL_BACKEND", "local").strip().lower()
    if backend == "http":
        base_url = os.environ.get("OPSPILOT_TOOL_BASE_URL", "http://127.0.0.1:18089")
        return HttpToolsClient(base_url)
    return LocalToolsClient()

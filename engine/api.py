# -*- coding: utf-8 -*-
"""OpsPilot Zero Web API（FastAPI）。

将多 Agent 事故处置引擎暴露为 REST 服务，供外部系统（监控平台、工单系统、
CI/CD 等）调用，实现真正的「零人工运维」接口化闭环。

启动：
  python3 engine/api.py [--host 0.0.0.0] [--port 18090]

接口：
  GET  /health                     健康检查
  GET  /scenarios                  列出可用场景
  POST /incidents                  创建事故任务，触发完整闭环（同步返回报告）
  POST /incidents/{id}/verify      单独触发恢复验证
  GET  /incidents/{id}             查询某次事故的处置状态（内存态）
  GET  /agents                     列出 4 个业务 Agent 的 identity 清单
  POST /agentteams/agents          列出 AgentTeams 运行时中的 agent
  POST /agentteams/chat            agent 间通信（对接已部署的 AgentTeams）
"""
from __future__ import annotations

import os
import sys
import uuid
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from agentteams_adapter import build_agentteams_runtime  # noqa: E402
from llm import build_llm  # noqa: E402
from orchestrator import run_incident  # noqa: E402
from tools_client import build_tools_client  # noqa: E402

app = FastAPI(title="OpsPilot Zero", version="1.0.0")

# 内存态存储（demo 用；生产可替换为 PolarDB/Redis）
_INCIDENT_STORE: Dict[str, Dict[str, Any]] = {}

# 4 个业务 Agent 的 identity（供 /agents 返回）
_AGENTS_IDENTITY = [
    {
        "id": "alert-intake",
        "name": "Alert Intake Agent",
        "mission": "归并客诉/告警/指标，输出事故候选、严重等级、时间线与影响面",
        "skills": ["alert-fusion", "impact-mapping"],
        "tools": ["mock_ticket", "mock_monitoring"],
    },
    {
        "id": "rca-analyst",
        "name": "RCA Analyst Agent",
        "mission": "关联日志/Trace/配置变更/慢SQL/Runbook，输出带置信度的根因排序",
        "skills": ["log-trace-rca", "data-advisor"],
        "tools": ["mock_logs", "mock_traces", "mock_config", "mock_database", "mock_runbook"],
    },
    {
        "id": "remediation-planner",
        "name": "Remediation Planner Agent",
        "mission": "将根因转化为修复/验证/回滚计划，按 L0-L3 风险分级",
        "skills": ["remediation-plan", "risk-guard"],
        "tools": ["mock_config", "mock_database", "mock_ticket"],
    },
    {
        "id": "recovery-verifier",
        "name": "Recovery Verifier Agent",
        "mission": "执行 L0/L1 动作语义，验证恢复，输出复盘要点",
        "skills": ["recovery-verify", "data-advisor"],
        "tools": ["mock_probe", "mock_monitoring", "mock_config", "mock_database"],
    },
]


class IncidentRequest(BaseModel):
    scenario_id: str = Field(..., description="场景 ID，如 db_pool_exhausted")
    incident_id: Optional[str] = Field(None, description="事故 ID，缺省自动生成")
    description: str = Field("", description="故障现象描述")


class ChatRequest(BaseModel):
    from_agent: str = Field(..., description="发起方 agent id")
    to_agent: str = Field(..., description="接收方 agent id")
    text: str = Field(..., description="消息内容")
    session_id: Optional[str] = Field(None, description="会话 ID（续聊用）")


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"ok": True, "service": "opspilot-zero", "llm_mode": os.environ.get("OPSPILOT_LLM_MODE", "mock")}


@app.get("/scenarios")
def scenarios() -> Dict[str, Any]:
    from mock_tools import list_scenarios  # noqa: PLC0415
    return {"ok": True, "scenarios": list_scenarios()}


@app.get("/agents")
def agents() -> Dict[str, Any]:
    return {"ok": True, "agents": _AGENTS_IDENTITY}


@app.post("/incidents")
def create_incident(req: IncidentRequest) -> Dict[str, Any]:
    incident_id = req.incident_id or f"INC-{uuid.uuid4().hex[:8].upper()}"
    tools = build_tools_client()
    llm = build_llm()
    incident = {
        "incident_id": incident_id,
        "scenario_id": req.scenario_id,
        "description": req.description,
    }
    try:
        report = run_incident(incident, tools, llm)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _INCIDENT_STORE[incident_id] = report
    return {"ok": True, "incident_id": incident_id, "report": report}


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str) -> Dict[str, Any]:
    if incident_id not in _INCIDENT_STORE:
        raise HTTPException(status_code=404, detail="incident not found")
    return {"ok": True, "report": _INCIDENT_STORE[incident_id]}


@app.post("/agentteams/agents")
def agentteams_agents() -> Dict[str, Any]:
    try:
        runtime = build_agentteams_runtime()
        return {"ok": True, "agents": runtime.list_agents()}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/agentteams/chat")
def agentteams_chat(req: ChatRequest) -> Dict[str, Any]:
    try:
        runtime = build_agentteams_runtime()
        result = runtime.chat(
            from_agent=req.from_agent,
            to_agent=req.to_agent,
            text=req.text,
            session_id=req.session_id,
        )
        return {"ok": True, **result}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc


if __name__ == "__main__":
    import argparse

    import uvicorn

    parser = argparse.ArgumentParser(description="OpsPilot Zero Web API")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", default=18090, type=int)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)

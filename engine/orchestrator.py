# -*- coding: utf-8 -*-
"""TeamLeader 编排器：任务拆解 → 串行调度 4 个业务 Agent → 状态追踪 → 报告汇总。

映射 AgentTeams 能力：
  - TeamLeader 角色：任务接收、拆解、调度、状态追踪、报告汇总
  - 串行调度：alert-intake → rca-analyst → remediation-planner → recovery-verifier
  - 上下文传递：Input/Output Contract（结构化中间产物）
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from agents import (
    AlertIntakeAgent,
    RcaAnalystAgent,
    RemediationPlannerAgent,
    RecoveryVerifierAgent,
)
from llm import BaseLLM, MockLLM
from tools_client import BaseToolsClient


class TeamLeader:
    """OpsPilot Zero 的编排主控。"""

    def __init__(self, tools: BaseToolsClient, llm: BaseLLM):
        self.tools = tools
        self.llm = llm
        self.agents = {
            "alert-intake": AlertIntakeAgent(tools),
            "rca-analyst": RcaAnalystAgent(tools),
            "remediation-planner": RemediationPlannerAgent(tools),
            "recovery-verifier": RecoveryVerifierAgent(tools),
        }
        self.state_trace: List[Dict[str, Any]] = []

    def _trace(self, step: str, detail: Dict[str, Any]) -> None:
        self.state_trace.append({"step": step, **detail})

    def dispatch(self, incident: Dict[str, Any]) -> Dict[str, Any]:
        """接收一条事故任务，完成端到端闭环。

        incident: {"incident_id", "scenario_id", "description"}
        """
        scenario_id = incident["scenario_id"]
        incident_id = incident.get("incident_id", "INC-????")

        report: Dict[str, Any] = {
            "incident_id": incident_id,
            "scenario_id": scenario_id,
            "description": incident.get("description", ""),
            "pipeline": {},
            "final_report": {},
        }

        # ── Step 1: Alert Intake ──
        self._trace("dispatch", {"to": "alert-intake", "incident_id": incident_id})
        intake_ctx = {"incident_id": incident_id}
        intake_result = self.agents["alert-intake"].run(scenario_id, intake_ctx)
        report["pipeline"]["alert_intake"] = intake_result
        self._trace("result", {"from": "alert-intake", "severity": intake_result["severity"]})

        # ── Step 2: RCA Analyst ──
        self._trace("dispatch", {"to": "rca-analyst", "context": "incident summary"})
        rca_result = self.agents["rca-analyst"].run(scenario_id, {"incident_summary": intake_result})
        report["pipeline"]["rca_analyst"] = rca_result
        self._trace("result", {"from": "rca-analyst", "root_cause": rca_result.get("top_candidate")})

        root_cause = (rca_result.get("top_candidate") or {}).get("root_cause", "unknown")

        # ── Step 3: Remediation Planner ──
        self._trace("dispatch", {"to": "remediation-planner", "root_cause": root_cause})
        plan_result = self.agents["remediation-planner"].run(scenario_id, {"root_cause": root_cause})
        report["pipeline"]["remediation_planner"] = plan_result
        self._trace("result", {"from": "remediation-planner", "risk": plan_result["risk_level"]})

        # ── Step 4: Recovery Verifier ──
        self._trace("dispatch", {"to": "recovery-verifier", "plan": plan_result})
        verify_result = self.agents["recovery-verifier"].run(
            scenario_id,
            {
                "plan": plan_result,
                "root_cause": root_cause,
                "before_metrics": intake_result.get("metrics", {}),
            },
        )
        report["pipeline"]["recovery_verifier"] = verify_result
        self._trace("result", {"from": "recovery-verifier", "recovered": verify_result["recovered"]})

        # ── 汇总最终事故报告 ──
        report["final_report"] = self._compose_report(intake_result, rca_result, plan_result, verify_result)
        report["state_trace"] = self.state_trace

        # ── LLM 增强（可选）：真实 LLM 时生成一段自然语言总结 ──
        report["final_report"]["summary"] = self._summarize(report["final_report"])

        return report

    def _compose_report(self, intake, rca, plan, verify) -> Dict[str, Any]:
        top = rca.get("top_candidate") or {}
        return {
            "影响范围": intake.get("affected_services", []),
            "严重等级": intake.get("severity"),
            "根因结论": top.get("root_cause", "unknown"),
            "置信度": top.get("confidence", 0.0),
            "关键证据": top.get("evidence", []),
            "缺失证据": rca.get("missing_evidence", []),
            "自动执行动作": [a.get("type") for a in verify.get("executed_actions", [])],
            "审批动作": [a.get("type") for a in verify.get("approval_actions", [])],
            "恢复状态": "已恢复" if verify.get("recovered") else "未恢复/待审批",
            "验证数据": verify.get("verification", []),
            "复盘要点": verify.get("postmortem_notes", []),
            "遥测改进建议": verify.get("telemetry_advice", []),
        }

    def _summarize(self, final_report: Dict[str, Any]) -> str:
        """用 LLM 生成自然语言总结（mock 模式返回结构化摘要，openai 模式调用模型）。"""
        if isinstance(self.llm, MockLLM):
            return self._mock_summary(final_report)
        system = "你是资深 SRE，用一段话总结一次事故处置的结论。"
        user = json.dumps(final_report, ensure_ascii=False)
        try:
            return self.llm.complete(system, user)
        except Exception as exc:  # noqa: BLE001
            return f"(LLM 总结失败，回退结构化摘要) {exc}"

    @staticmethod
    def _mock_summary(final_report: Dict[str, Any]) -> str:
        rc = final_report.get("根因结论", "unknown")
        conf = final_report.get("置信度", 0)
        rec = final_report.get("恢复状态", "未知")
        actions = final_report.get("自动执行动作", [])
        approvals = final_report.get("审批动作", [])
        return (
            f"事故根因判定为「{rc}」，置信度 {conf:.0%}。"
            f"自动执行动作：{actions or '无'}；需审批动作：{approvals or '无'}。"
            f"当前恢复状态：{rec}。"
        )


def run_incident(incident: Dict[str, Any], tools: BaseToolsClient, llm: BaseLLM) -> Dict[str, Any]:
    leader = TeamLeader(tools, llm)
    return leader.dispatch(incident)

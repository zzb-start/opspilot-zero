# -*- coding: utf-8 -*-
"""OpsPilot Zero 4 个业务 Agent 的可执行引擎。

每个 Agent 遵循：
  - 明确的身份与能力边界（职责分离）
  - Input/Output Contract（结构化上下文传递）
  - 五态状态机（observed/inferred/proposed/executed/verified）
  - 通过工具客户端主动取证（不要求用户补齐证据）

推理策略：优先用确定性逻辑完成编排与证据判定（保证可复现、可审计），
LLM 作为可选增强（当 OPSPILOT_LLM_MODE=openai 时参与文本润色与假设生成）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from tools_client import BaseToolsClient


# ── 五态状态机常量 ──────────────────────────────────────────
OBSERVED = "observed"
INFERRED = "inferred"
PROPOSED = "proposed"
EXECUTED = "executed"
VERIFIED = "verified"


class Agent:
    """Agent 基类。"""

    name = "agent"
    mission = ""

    def __init__(self, tools: BaseToolsClient):
        self.tools = tools

    def run(self, scenario_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError


class AlertIntakeAgent(Agent):
    """告警接入与影响面分析 Agent。"""

    name = "alert-intake"
    mission = "归并客诉/告警/指标，输出事故候选、严重等级、时间线与影响面。"

    def run(self, scenario_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        complaint = self.tools.call(scenario_id, "mock_ticket.get_customer_complaint", {})
        alerts = self.tools.call(scenario_id, "mock_monitoring.list_alerts", {})
        metrics = self.tools.call(scenario_id, "mock_monitoring.query_metrics", {"phase": "before"})

        # 严重等级：取最高告警级别
        order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}
        severity = min(
            (a.get("severity", "P4") for a in alerts),
            key=lambda s: order.get(s, 99),
            default="P4",
        )

        # 受影响服务（去重保序）
        affected = []
        for a in alerts:
            svc = a.get("service")
            if svc and svc not in affected:
                affected.append(svc)

        # 时间线：告警按时间排序
        timeline = [
            {
                "time": a.get("time"),
                "event": a.get("name"),
                "evidence_ref": a.get("evidence_ref"),
                "state": OBSERVED,
            }
            for a in sorted(alerts, key=lambda x: x.get("time", ""))
        ]

        symptoms = [f"{a.get('service')}::{a.get('name')}={a.get('value')}{a.get('unit','')}" for a in alerts]

        return {
            "incident_id": context.get("incident_id", "INC-????"),
            "scenario_id": scenario_id,
            "severity": severity,
            "affected_services": affected,
            "timeline": timeline,
            "symptoms": symptoms,
            "complaint": complaint,
            "metrics": metrics,
            "evidence_refs": [a.get("evidence_ref") for a in alerts if a.get("evidence_ref")],
            "data_gaps": [],
        }


class RcaAnalystAgent(Agent):
    """根因定位与证据链分析 Agent。"""

    name = "rca-analyst"
    mission = "关联日志/Trace/配置变更/慢SQL/Runbook，输出带置信度的根因候选排序。"

    def run(self, scenario_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        logs = self.tools.call(scenario_id, "mock_logs.search_logs", {})
        traces = self.tools.call(scenario_id, "mock_traces.query_traces", {})
        changes = self.tools.call(scenario_id, "mock_config.list_changes", {})
        slow_queries = self.tools.call(scenario_id, "mock_database.list_slow_queries", {})
        runbooks = self.tools.call(scenario_id, "mock_runbook.search", {"query": None})

        evidence: List[Dict[str, Any]] = []
        candidates: List[Dict[str, Any]] = []

        # 证据 1：配置变更（强信号）
        for ch in changes:
            evidence.append({
                "type": "config_change",
                "state": OBSERVED,
                "detail": f"{ch.get('key')} {ch.get('old_value')} -> {ch.get('new_value')} @ {ch.get('time')}",
                "raw": ch,
            })

        # 证据 2：错误日志（强信号）
        error_logs = [l for l in logs if l.get("level") == "ERROR"]
        for l in error_logs:
            evidence.append({
                "type": "error_log",
                "state": OBSERVED,
                "detail": l.get("message", ""),
                "raw": l,
            })

        # 证据 3：Trace 慢 span（强信号）
        for t in traces:
            slow_spans = [s for s in t.get("spans", []) if s.get("duration_ms", 0) > 2000 or s.get("status")]
            if slow_spans:
                evidence.append({
                    "type": "trace_span",
                    "state": OBSERVED,
                    "detail": f"{t.get('endpoint')} spans={[s.get('service') for s in slow_spans]}",
                    "raw": t,
                })

        # 证据 4：慢 SQL（中等信号）
        for sq in slow_queries:
            evidence.append({
                "type": "slow_sql",
                "state": OBSERVED,
                "detail": f"digest={sq.get('digest')} rows_examined={sq.get('rows_examined')}",
                "raw": sq,
            })

        # 证据 5：Runbook 匹配（辅助信号）
        for rb in runbooks:
            evidence.append({
                "type": "runbook_match",
                "state": OBSERVED,
                "detail": rb.get("title", ""),
                "raw": rb,
            })

        # ── 根因判定（确定性规则，保证可复现）──
        root_cause = None
        confidence = 0.0

        # 场景 1：存在配置变更 + 连接池相关错误日志
        if changes and any("pool" in l.get("message", "").lower() or "connection" in l.get("message", "").lower() for l in error_logs):
            root_cause = "db_pool_exhausted"
            confidence = 0.92
            reason = "配置变更与连接池错误日志在时间窗内对齐"
        # 场景 2：存在慢 SQL + CPU/慢SQL告警
        elif slow_queries:
            root_cause = "slow_sql_degradation"
            confidence = 0.85
            reason = "慢 SQL 高扫描行数与慢 SQL 告警对齐"
        else:
            root_cause = "unknown"
            confidence = 0.3
            reason = "证据不足"

        if root_cause and root_cause != "unknown":
            candidates.append({
                "root_cause": root_cause,
                "confidence": confidence,
                "evidence": [e["detail"] for e in evidence],
                "state": INFERRED,
                "reasoning": reason,
            })

        missing = []
        if not changes:
            missing.append("config change audit log")
        if not traces:
            missing.append("distributed trace for affected endpoint")
        if not error_logs:
            missing.append("error logs")

        return {
            "top_candidate": candidates[0] if candidates else None,
            "candidates": candidates,
            "evidence": evidence,
            "missing_evidence": missing,
        }


class RemediationPlannerAgent(Agent):
    """修复规划与风险门控 Agent。"""

    name = "remediation-planner"
    mission = "将根因结论转化为修复/验证/回滚计划，并按 L0-L3 风险分级。"

    # 风险分级规则
    RISK_LEVELS = {"L0": 0, "L1": 1, "L2": 2, "L3": 3}

    def _classify(self, action_type: str) -> str:
        """确定性风险分级。"""
        auto_exec = {"rollback_config": "L1", "enable_read_cache": "L1"}
        approval_only = {"create_index_plan": "L3"}
        if action_type in auto_exec:
            return auto_exec[action_type]
        if action_type in approval_only:
            return approval_only[action_type]
        return "L2"  # 未知动作默认保守分级

    def run(self, scenario_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        root_cause = context.get("root_cause", "")
        runbooks = self.tools.call(scenario_id, "mock_runbook.search", {})
        changes = self.tools.call(scenario_id, "mock_config.list_changes", {})

        auto_actions: List[Dict[str, Any]] = []
        approval_actions: List[Dict[str, Any]] = []

        if root_cause == "db_pool_exhausted":
            # 回滚配置（L1 可逆低风险）
            rollback = changes[0].get("rollback_action", {}) if changes else {}
            auto_actions.append({
                "id": "A1",
                "type": "rollback_config",
                "risk_level": "L1",
                "auto_allowed": True,
                "state": PROPOSED,
                "reason": "回滚到 last-known-good 配置，可逆",
                "payload": rollback,
            })
            rollback_point = "若回滚后指标未恢复，恢复到变更前配置并升级调查"

        elif root_cause == "slow_sql_degradation":
            # 读缓存缓解（L1）+ 建索引（L3 审批）
            auto_actions.append({
                "id": "A1",
                "type": "enable_read_cache",
                "risk_level": "L1",
                "auto_allowed": True,
                "state": PROPOSED,
                "reason": "读缓存为低风险缓解，可逆",
                "payload": {"endpoint": "/api/order/history"},
            })
            approval_actions.append({
                "id": "A2",
                "type": "create_index_plan",
                "risk_level": "L3",
                "auto_allowed": False,
                "state": PROPOSED,
                "reason": "DDL/建索引为高风险操作，需 DBA 审批",
                "payload": {"digest": "8f0a", "suggested_index": "idx_order_history_created", "risk_level": "L3"},
            })
            rollback_point = "读缓存可随时关闭；建索引需评估写入放大后审批"
        else:
            rollback_point = "根因未知，仅生成观察计划"

        validation = [
            {"metric": "gateway_5xx_percent", "criterion": "< 1.0"},
            {"metric": "order_p99_ms", "criterion": "< 1000"},
        ]

        return {
            "risk_level": max([a["risk_level"] for a in auto_actions + approval_actions], key=lambda r: self.RISK_LEVELS[r], default="L0"),
            "auto_actions": auto_actions,
            "approval_actions": approval_actions,
            "validation": validation,
            "rollback_point": rollback_point,
        }


class RecoveryVerifierAgent(Agent):
    """恢复验证与复盘 Agent。"""

    name = "recovery-verifier"
    mission = "执行 L0/L1 低风险动作语义，验证业务恢复，输出复盘要点。"

    def run(self, scenario_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        plan = context.get("plan", {})
        auto_actions = plan.get("auto_actions", [])
        approval_actions = plan.get("approval_actions", [])

        executed: List[Dict[str, Any]] = []
        approval_tasks: List[Dict[str, Any]] = []

        # 执行 L0/L1 自动动作
        for action in auto_actions:
            if not action.get("auto_allowed", False):
                continue
            atype = action["type"]
            payload = action.get("payload", {})
            if atype == "rollback_config":
                result = self.tools.call(scenario_id, "mock_config.rollback_config", {"action": payload})
            elif atype == "enable_read_cache":
                result = self.tools.call(scenario_id, "mock_database.enable_read_cache", payload)
            else:
                result = {"status": "skipped", "action": atype}
            executed.append({
                "id": action["id"],
                "type": atype,
                "state": EXECUTED,
                "result": result,
            })

        # 审批动作：仅生成审批计划，不执行
        for action in approval_actions:
            if action["type"] == "create_index_plan":
                task = self.tools.call(
                    scenario_id,
                    "mock_ticket.create_approval_task",
                    {"title": f"审批: {action['reason']}", "details": action},
                )
                approval_tasks.append({
                    "id": action["id"],
                    "type": action["type"],
                    "state": PROPOSED,  # 仍是"建议"状态，绝不标 executed
                    "approval_ticket": task,
                })

        # 验证恢复：查询 after 指标 + 探针
        after_metrics = self.tools.call(scenario_id, "mock_monitoring.query_metrics", {"phase": "after"})
        probe = self.tools.call(scenario_id, "mock_probe.check_endpoint", {"endpoint": "/api/order/create"})

        recovered = probe.get("status") == "ok"

        verification = [{
            "metric": "order_p99_ms",
            "before": context.get("before_metrics", {}).get("order_create_p99_ms"),
            "after": after_metrics.get("order_create_p99_ms"),
            "state": VERIFIED if recovered else OBSERVED,
        }]

        postmortem = []
        if context.get("root_cause") == "db_pool_exhausted":
            postmortem.append("配置变更降低了连接池上限，建议增加配置变更的容量评估卡点")
        elif context.get("root_cause") == "slow_sql_degradation":
            postmortem.append("历史查询扫描行数过高，建议补充索引并开启慢SQL巡检")

        return {
            "recovered": recovered,
            "executed_actions": executed,
            "approval_actions": approval_tasks,
            "verification": verification,
            "probe": probe,
            "postmortem_notes": postmortem,
            "telemetry_advice": [
                "连接池 wait-time 直方图（区分池耗尽 vs 慢查询）",
                "配置变更的容量评估审计",
            ],
        }

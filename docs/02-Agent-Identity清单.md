# Agent Identity 清单（附录 A）

> 本清单对应「参赛手册-附录 A」，说明多 Agent 系统中各 Agent 的身份属性、能力边界与协同关系。

## 1. 系统概览

| 属性 | 值 |
| --- | --- |
| 协同框架 | AgentTeams（Hiclaw） |
| Agent 总数 | 5（1 TeamLeader + 4 业务 Agent） |
| 运行时 | qwenpow（copow / QwenPaw） |
| 创建策略 | manager 串行创建 4 业务 Worker；创建 Team 时生成独立 TeamLeader Worker |
| 通信机制 | Matrix 房间（Team 房间 + 各 Worker 房间） |

### 核心设计原则

1. **职责分离（Separation of Duties）**：调查（RCA Analyst）、决策（Remediation Planner）、验证（Recovery Verifier）由不同 Agent 承担，避免「自己证明自己正确」，保证结论可交叉审计。
2. **Manager / TeamLeader 边界**：Manager 负责资源治理（创建、管理 Agent/Team），TeamLeader 负责业务任务编排；事故任务只发给 TeamLeader，不发给 Manager。
3. **五态状态机**：所有结论字段严格区分 `observed`（观察到）/ `inferred`（推断）/ `proposed`（建议）/ `executed`（已执行）/ `verified`（已验证），从协议层防止结论漂移。

## 2. Agent Identity 明细

### 2.1 opspilot-zero-demo-leader（TeamLeader）

| 维度 | 说明 |
| --- | --- |
| 身份 | 团队调度主控，事故任务的唯一入口 |
| 职责 | 接收事故任务、提取 incident_id/scenario_id、任务拆解与分发、汇总最终事故报告 |
| 能力边界 | 不直接执行诊断或修复动作，不调用业务工具；只做编排、状态追踪与结果汇总 |
| 上游 | 用户在 Team 房间通过 @ 提及下发任务 |
| 下游 | 调度 alert-intake → rca-analyst → remediation-planner → recovery-verifier |
| 关键约束 | 必须是独立 Worker，禁止由任一业务 Worker 兼任 |

### 2.2 alert-intake（Alert Intake Agent）

| 维度 | 说明 |
| --- | --- |
| 身份 | 告警接入与影响面分析 Agent |
| 职责 | 归并客诉/告警/指标，输出事故候选、严重等级、时间线、影响面 |
| 能力边界 | 只做聚合与影响面推断，不做根因定位与修复 |
| 关键 Skill | `alert-fusion`、`impact-mapping` |
| 工具 | `mock_ticket`、`mock_monitoring` |
| 输出 | `{incident_id, severity, affected_services, timeline, symptoms, evidence_refs}` |

### 2.3 rca-analyst（RCA Analyst Agent）

| 维度 | 说明 |
| --- | --- |
| 身份 | 根因定位与分析 Agent |
| 职责 | 关联日志/Trace/配置变更/慢 SQL/Runbook，输出带置信度的根因候选排序与证据链 |
| 能力边界 | 只做根因定位与证据采集建议，不执行修复动作 |
| 关键 Skill | `log-trace-rca`、`data-advisor` |
| 工具 | `mock_logs`、`mock_traces`、`mock_config`、`mock_database`、`mock_runbook` |
| 输出 | `{top_candidate{root_cause,confidence,evidence}, candidates, missing_evidence}` |

### 2.4 remediation-planner（Remediation Planner Agent）

| 维度 | 说明 |
| --- | --- |
| 身份 | 修复规划与风险门控 Agent |
| 职责 | 将根因结论转化为修复/验证/回滚计划，并按风险分级决定自动执行或审批 |
| 能力边界 | 只做规划与风险判定，L2/L3 动作只生成审批计划，不实际执行 |
| 关键 Skill | `remediation-plan`、`risk-guard` |
| 工具 | `mock_config`、`mock_database`、`mock_ticket` |
| 输出 | `{risk_level, auto_execute, auto_actions, approval_actions, validation, rollback_point}` |

### 2.5 recovery-verifier（Recovery Verifier Agent）

| 维度 | 说明 |
| --- | --- |
| 身份 | 恢复验证与复盘 Agent |
| 职责 | 执行 L0/L1 低风险动作语义、验证业务恢复、输出复盘要点与遥测采集建议 |
| 能力边界 | 只处理 L0/L1 执行语义；L2/L3 只确认审批计划已生成，不做实际执行 |
| 关键 Skill | `recovery-verify`、`data-advisor` |
| 工具 | `mock_config`、`mock_database`、`mock_probe`、`mock_monitoring` |
| 输出 | `{recovered, executed_actions, approval_actions, verification, postmortem_notes, telemetry_advice}` |

## 3. 协同关系（矩阵）

| | leader | alert-intake | rca-analyst | remediation-planner | recovery-verifier |
| --- | --- | --- | --- | --- | --- |
| leader | — | 分发事故摘要 | 分发根因任务 | 分发修复任务 | 分发验证任务 |
| alert-intake | 上报事故候选 | — | 提供事故摘要 | — | — |
| rca-analyst | 上报根因 | — | — | 提供根因结论 | — |
| remediation-planner | 上报修复计划 | — | — | — | 提供修复计划 |
| recovery-verifier | 上报恢复结果 | — | — | — | — |

## 4. 风险职责分配

| 风险等级 | 含义 | 责任 Agent |
| --- | --- | --- |
| L0 | 只读诊断 | 任意 Agent 可执行 |
| L1 | 可逆低风险动作 | remediation-planner 判定 → recovery-verifier 执行 |
| L2 | 灰度/部分生产影响 | remediation-planner 生成审批计划（不执行） |
| L3 | 数据/DDL/破坏性操作 | remediation-planner 生成审批计划（永不自动执行） |

## 5. 工具权限矩阵

| 工具类 | RCA Analyst | Remediation Planner | Recovery Verifier |
| --- | --- | --- | --- |
| 监控/日志/Trace/Runbook | 只读 | 只读 | 只读 |
| 配置（list_changes） | 只读 | 只读 | 只读 |
| 配置（rollback_config） | — | 规划 | L1 执行 |
| 数据库（慢SQL/读缓存） | 只读 | 规划 | L1 执行 |
| 数据库（DDL/建索引） | — | 仅生成审批计划 | — |
| 工单（客诉） | 只读 | 只读 | 只读 |
| 工单（建审批单） | — | 创建 | — |
| 探针 | — | — | 只读 |

> 工具密钥经 Higress AI 网关统一治理，Worker 不直接持有真实服务密钥；高风险 DDL 需审批后由受控执行端完成，而非由 Agent 直接执行。

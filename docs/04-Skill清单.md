# Skill 清单

> 本文件对照赛题 2.1，逐 Skill 说明名称、用途、输入输出、调用条件、依赖工具、失败处理、安全边界、复用价值与协同关系。

## 0. Skill 总览

| Skill | 归属 Agent | 一句话用途 |
| --- | --- | --- |
| `alert-fusion` | alert-intake | 归并客诉/告警/指标为事故候选 |
| `impact-mapping` | alert-intake | 映射影响面与严重等级 |
| `log-trace-rca` | rca-analyst | 关联日志/Trace/变更/慢SQL，输出带置信度的根因排序 |
| `data-advisor` | rca-analyst / recovery-verifier | 识别缺失遥测并给出采集建议 |
| `remediation-plan` | remediation-planner | 生成修复/验证/回滚计划 |
| `risk-guard` | remediation-planner | 按风险分级决定自动执行或审批 |
| `recovery-verify` | recovery-verifier | 验证恢复与复盘 |

---

## 1. alert-fusion

| 维度 | 说明 |
| --- | --- |
| 用途 | 将零散客诉、监控告警、高层指标归并为单一事故候选 |
| 输入 | 客诉文本与时间戳；告警列表（服务/严重级/指标/值/单位/时间）；事故前指标快照；可选工单元数据 |
| 输出 | `{severity, affected_services, timeline, symptoms, evidence_refs, data_gaps}` |
| 调用条件 | Agent 收到多条时间相近的告警/客诉，需判断是否属于同一事故 |
| 依赖工具 | `mock_ticket.get_customer_complaint`、`mock_monitoring.list_alerts`、`mock_monitoring.query_metrics` |
| 失败处理 | 关键字段缺失时保留信号并标记 `data_gaps`，不丢弃；不下游传递 |
| 安全边界 | 不合并仅时间相近的无关告警；存在 P1 与用户影响时禁止降级 |
| 复用价值 | 任何多源告警降噪场景通用，是告警聚合的标准范式 |
| 协同关系 | 为 rca-analyst 提供事故候选与证据索引 |

## 2. impact-mapping

| 维度 | 说明 |
| --- | --- |
| 用途 | 将技术症状映射为受影响服务/接口/用户动作与初始严重等级 |
| 输入 | `alert-fusion` 的告警簇；客诉与业务上下文；网关/应用/数据库/业务指标；服务-接口映射 |
| 输出 | `{affected_services, affected_endpoints, affected_user_actions, severity, impact_summary, data_gaps}` |
| 调用条件 | 告警聚合完成后，需生成面向运营的影响面摘要 |
| 依赖工具 | `mock_monitoring.query_metrics`、`mock_ticket.get_customer_complaint` |
| 失败处理 | 映射依赖不完整遥测时显式标注不确定性，不臆断用户动作 |
| 安全边界 | 无客诉/端点/Runbook 佐证时禁止推断用户动作 |
| 复用价值 | 影响面评估可复用于告警分级、通知路由、SLA 计算 |
| 协同关系 | 为 leader 和下游提供可读的影响面摘要与严重等级 |

## 3. log-trace-rca

| 维度 | 说明 |
| --- | --- |
| 用途 | 关联日志、Trace、配置变更、慢SQL、指标、Runbook，输出带置信度的根因候选排序 |
| 输入 | alert-intake 的事故摘要；日志/Trace/指标/变更/慢SQL/Runbook 匹配；时间窗口与受影响服务 |
| 输出 | `{top_candidate{root_cause,confidence,evidence}, candidates, missing_evidence}` |
| 调用条件 | 事故摘要就绪，需进入根因定位阶段 |
| 依赖工具 | `mock_logs.search_logs`、`mock_traces.query_traces`、`mock_config.list_changes`、`mock_database.list_slow_queries`、`mock_runbook.search` |
| 失败处理 | 证据不足时输出 `missing_evidence` 采集建议，而非强推结论 |
| 安全边界 | 禁止单条证据定强根因；不得混淆「缓解成功」与「根因证明」 |
| 复用价值 | 证据驱动的 RCA 范式，可复用于日志分析、慢SQL 治理等场景 |
| 协同关系 | 为 remediation-planner 提供带证据链的根因结论 |

## 4. data-advisor

| 维度 | 说明 |
| --- | --- |
| 用途 | 事故处置后识别缺失的可观测/审计/诊断数据，给出采集建议 |
| 输入 | 根因候选与证据链；RCA 中缺失证据；修复与验证结果；现有遥测 |
| 输出 | `{must_have, nice_to_have, reasoning}` |
| 调用条件 | RCA 或恢复验证后发现证据缺口，需沉淀改进建议 |
| 依赖工具 | 复用已有工具查询结果，不新增工具 |
| 失败处理 | 建议必须对应事故中实际观测到的缺口，不泛泛而谈 |
| 安全边界 | 不采集敏感负载数据；优先稳定遥测契约而非一次性手工采集 |
| 复用价值 | 将单次事故经验转化为遥测建设路线，是经验沉淀的关键 |
| 协同关系 | 被 rca-analyst 与 recovery-verifier 共同使用，产出闭环末尾的改进项 |

## 5. remediation-plan

| 维度 | 说明 |
| --- | --- |
| 用途 | 将根因结论转化为有序的修复/验证/回滚/审批步骤 |
| 输入 | rca-analyst 的根因候选与置信度；证据链与 Runbook 匹配；可用回滚点；risk-guard 风险判定 |
| 输出 | `{actions[{id,type,risk_level,auto_allowed,reason}], validation, rollback_point, approval_required_actions}` |
| 调用条件 | 根因确定后，需规划安全可执行的处置 |
| 依赖工具 | `mock_config.rollback_config`、`mock_database.create_index_plan`、`mock_ticket.create_approval_task` |
| 失败处理 | 缺少回滚点或验证指标时，将动作降级为审批项 |
| 安全边界 | 破坏性/DDL 动作禁止自动执行；每个动作必须有验证与回滚指引 |
| 复用价值 | 修复规划范式可复用于发布、变更、容量调整等变更管理场景 |
| 协同关系 | 为 recovery-verifier 提供可执行或可验证的计划 |

## 6. risk-guard

| 维度 | 说明 |
| --- | --- |
| 用途 | 按 L0–L3 风险分级，判定动作是否可自动执行或必须转审批 |
| 输入 | 动作类型与目标；可逆性与爆炸半径；数据/DDL/流量影响；已有审批或回滚点 |
| 输出 | `{risk_level, auto_allowed, approval_reason, required_approver}` |
| 调用条件 | 任何修复动作执行前的风险门控 |
| 依赖工具 | 无（纯规则判定 Skill） |
| 失败处理 | 不确定时按更高风险等级处理（保守优先） |
| 安全边界 | 数据删除/DDL/不可逆/大范围流量切换永不自动执行 |
| 复用价值 | 风险分级门控可复用于所有高风险自动化场景 |
| 协同关系 | 为 remediation-plan 与 recovery-verifier 提供风险决策依据 |

## 7. recovery-verify

| 维度 | 说明 |
| --- | --- |
| 用途 | 验证已执行的修复/缓解是否真正恢复用户面与指标健康 |
| 输入 | 已执行的低风险动作；审批动作及工单ID；before/after 指标；探针结果；RCA 与修复计划 |
| 输出 | `{recovered, executed_actions, approval_actions, verification, residual_risks, postmortem_notes}` |
| 调用条件 | 修复计划执行（或审批项生成）后进入验证阶段 |
| 依赖工具 | `mock_config.rollback_config`、`mock_database.enable_read_cache`、`mock_probe.check_endpoint`、`mock_monitoring.query_metrics` |
| 失败处理 | after 指标缺失时标记恢复「未验证」，不谎报恢复 |
| 安全边界 | 审批动作不得报告为已执行；恢复必须基于用户面探针或关键指标 |
| 复用价值 | 恢复验证范式可复用于发布验证、变更回滚验证等 |
| 协同关系 | 将恢复结果与复盘要点回传给 leader 汇总 |

---

## 8. 五态状态机（跨 Skill 的结论防漂移机制）

所有 Skill 的输出契约中，结论/动作字段强制使用五态标记，防止语义漂移：

| 状态 | 含义 | 示例 |
| --- | --- | --- |
| `observed` | 已由工具证据观察到的客观事实 | 日志显示连接池超时 |
| `inferred` | 由证据推理得出的结论 | 配置变更导致连接池耗尽 |
| `proposed` | 建议但尚未执行的动作 | 建议建索引 |
| `executed` | 已实际执行的动作 | 配置已回滚 |
| `verified` | 已通过验证确认的结果 | 恢复指标回归正常 |

**关键约束**：`risk-guard` 保证破坏性动作永不进入 `executed`；`recovery-verify` 保证审批动作不得标记为 `executed`，after 指标缺失时不得标记为 `verified`。这一机制在 Skill 的 Guardrails 中逐条落实。

## 9. Skill 与多 Agent 协同流程关系

```
alert-fusion ──> impact-mapping ──> log-trace-rca ──> remediation-plan ──> recovery-verify
   (聚合)          (影响面)          (根因)             (规划+风险门控)        (验证+复盘)
     │                                  │                     │
     └── data-advisor ──────────────────┴────── risk-guard ────┘
```

- 每个 Skill 是「任务能力抽象层」，Agent 通过调用 Skill 而非硬编码逻辑完成任务；
- Skill 之间有明确的输入/输出契约衔接，形成可追踪的能力链；
- 所有 Skill 沉淀为 Registry 资源，跨事故、跨团队复用。

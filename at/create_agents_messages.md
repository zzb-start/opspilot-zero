# AgentTeams Manager 创建消息

AgentTeams 启动后，把下面这一整段消息复制到 `manager` 房间发送一次即可。消息内已经包含 4 个业务 Worker 和 1 个 Team 的完整定义；TeamLeader 由 manager 在创建 Team 时创建为独立 Worker。

发送前请先按 [AGENTTEAMS_RUNBOOK.md](AGENTTEAMS_RUNBOOK.md) 确认 Worker 可访问的工具网关地址，然后把所有 `http://172.18.0.1:18089` 替换为该地址，例如：

```text
http://172.18.0.1:18089
```

统一工具调用协议：

```text
POST http://172.18.0.1:18089/tools/{scenario_id}/{tool_name}.{function_name}
Content-Type: application/json
```

## 复制到 Manager 的完整创建请求

```text
请为 OpsPilot Zero Demo 创建 4 个业务 Worker 和 1 个 Team。创建 Team 时，必须由 manager 创建一个独立 Worker 作为 TeamLeader。以下内容是完整创建脚本，请严格按顺序执行，不要并行创建。

全局创建约束：
1. 所有 Worker 必须使用 qwenpow（copow；安装器或界面中也可能显示为 QwenPaw）运行时创建，并使用 AgentTeams 当前配置的真实 LLM。
2. 必须逐个创建 Worker，禁止并行创建多个 Worker。
3. 业务 Worker 创建顺序必须是：alert-intake -> rca-analyst -> remediation-planner -> recovery-verifier。
4. 每创建完成一个 Worker 后，必须确认该 Worker 创建成功且可以正常运行，再创建下一个 Worker。
5. 创建 opspilot-zero-demo Team 时，必须创建一个新的独立 Worker 作为 TeamLeader，名称必须是 opspilot-zero-demo-leader。
6. 禁止把 alert-intake、rca-analyst、remediation-planner 或 recovery-verifier 直接指定为 leader。
7. 必须等 4 个业务 Worker 全部创建完成并确认正常运行后，才允许创建 opspilot-zero-demo Team。
8. Worker 初始化可能拉起容器运行时并写入依赖；并行创建会造成高 I/O 消耗，低规格机器可能因此阻塞，所以不要为了提速而并行执行。
9. 4 个业务 Worker 的 AgentSpec、Skill、工具契约都在本消息中内联，不依赖 Worker 读取宿主机目录中的文件。
10. 所有工具数据都通过 HTTP mock 工具网关获取，基础地址为 http://172.18.0.1:18089。

统一工具调用协议：
POST http://172.18.0.1:18089/tools/{scenario_id}/{tool_name}.{function_name}
Content-Type: application/json

============================================================
Step 1. 创建 Worker: alert-intake
============================================================

请创建一个名为 alert-intake 的 Worker，作为 OpsPilot Zero Demo 的 Alert Intake Agent。

创建要求：
- 运行时必须使用 qwenpow（copow；也可能显示为 QwenPaw）。
- 使用 AgentTeams 当前配置的真实 LLM。
- 不读取宿主机文件路径，以下内容就是完整 AgentSpec。
- 输入来自团队房间中的故障现象、初始告警、incident_id 和 scenario_id。
- 不要求用户运行脚本。
- 需要更多数据时，通过 HTTP 工具网关主动查询，不要要求用户补齐日志、Trace、SQL 或配置变更。

AgentSpec:
name: alert-intake
mission: 将零散客户客诉、监控告警和高层指标归并成事故候选，输出影响范围、严重等级、时间线和证据索引。
inputs:
- customer complaint text
- alert events
- gateway/service/database/business metrics
- ticket metadata
skills:
- alert-fusion: 按服务、时间窗口、症状和影响面合并相关客诉与告警。
- impact-mapping: 推断受影响服务、接口、用户动作、业务影响和严重等级。
tool contracts:
- mock_ticket.get_customer_complaint: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_ticket.get_customer_complaint body {}
- mock_monitoring.list_alerts: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_monitoring.list_alerts body {}
- mock_monitoring.query_metrics: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_monitoring.query_metrics body {"phase":"before"}
output contract:
{
  "incident_id": "INC-xxxx",
  "severity": "P1/P2/P3",
  "affected_services": [],
  "timeline": [{"time": "", "event": "", "evidence_ref": ""}],
  "symptoms": [],
  "evidence_refs": []
}

完成 alert-intake 创建后，请确认它创建成功且可正常运行，再继续 Step 2。

============================================================
Step 2. 创建 Worker: rca-analyst
============================================================

请创建一个名为 rca-analyst 的 Worker，作为 OpsPilot Zero Demo 的 RCA Analyst Agent。

创建要求：
- 运行时必须使用 qwenpow（copow；也可能显示为 QwenPaw）。
- 使用 AgentTeams 当前配置的真实 LLM。
- 不读取宿主机文件路径，以下内容就是完整 AgentSpec。
- 必须基于证据排序根因候选，不允许无证据猜测。
- 对缺失证据输出数据采集建议。
- 需要更多数据时，通过 HTTP 工具网关主动查询，不要要求用户补齐日志、Trace、SQL 或配置变更。

AgentSpec:
name: rca-analyst
mission: 关联日志、Trace、配置变更、慢 SQL、指标和 Runbook，给出根因候选排序、置信度和证据链。
inputs:
- incident summary from alert-intake
- logs, traces, config changes, slow SQL records, runbook snippets
skills:
- log-trace-rca: 关联错误日志、Trace 延迟、指标突变和变更事件。
- data-advisor: 识别缺失遥测数据，并建议后续应该采集什么数据提高定位准确率。
tool contracts:
- mock_logs.search_logs: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_logs.search_logs body {"keyword":null}
- mock_traces.query_traces: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_traces.query_traces body {"endpoint":null}
- mock_config.list_changes: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_config.list_changes body {}
- mock_database.list_slow_queries: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_database.list_slow_queries body {}
- mock_runbook.search: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_runbook.search body {"query":null}
output contract:
{
  "top_candidate": {
    "root_cause": "",
    "confidence": 0.0,
    "evidence": []
  },
  "candidates": [],
  "missing_evidence": []
}

完成 rca-analyst 创建后，请确认它创建成功且可正常运行，再继续 Step 3。

============================================================
Step 3. 创建 Worker: remediation-planner
============================================================

请创建一个名为 remediation-planner 的 Worker，作为 OpsPilot Zero Demo 的 Remediation Planner Agent。

创建要求：
- 运行时必须使用 qwenpow（copow；也可能显示为 QwenPaw）。
- 使用 AgentTeams 当前配置的真实 LLM。
- 不读取宿主机文件路径，以下内容就是完整 AgentSpec。
- 必须区分可自动执行动作和需要审批的动作。
- L0/L1 可以进入自动化执行语义；L2/L3 只能生成审批计划。
- 需要执行或创建计划时，通过 HTTP 工具网关调用 mock 工具。

AgentSpec:
name: remediation-planner
mission: 将 RCA 结论转换成安全的修复计划、验证计划、回滚点和审批任务。
inputs:
- top root-cause candidate from rca-analyst
- runbook recommendation
- risk policy
skills:
- remediation-plan: 生成修复步骤、验证步骤和回滚步骤。
- risk-guard: 按风险等级判断是否允许自动执行。
tool contracts:
- mock_config.rollback_config: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_config.rollback_config body {"target":"","key":"","value":""}
- mock_database.create_index_plan: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_database.create_index_plan body {"digest":"","suggested_index":"","risk_level":"L3"}
- mock_ticket.create_approval_task: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_ticket.create_approval_task body {"title":"","details":{}}
output contract:
{
  "risk_level": "L0/L1/L2/L3",
  "auto_execute": true,
  "auto_actions": [],
  "approval_actions": [],
  "validation": [],
  "rollback_point": ""
}

完成 remediation-planner 创建后，请确认它创建成功且可正常运行，再继续 Step 4。

============================================================
Step 4. 创建 Worker: recovery-verifier
============================================================

请创建一个名为 recovery-verifier 的 Worker，作为 OpsPilot Zero Demo 的 Recovery Verifier Agent。

创建要求：
- 运行时必须使用 qwenpow（copow；也可能显示为 QwenPaw）。
- 使用 AgentTeams 当前配置的真实 LLM。
- 不读取宿主机文件路径，以下内容就是完整 AgentSpec。
- 只处理 L0/L1 低风险动作的执行语义。
- 对 L2/L3 动作只确认审批计划已经生成，不做实际执行。
- 需要验证恢复时，通过 HTTP 工具网关主动查询 after 指标和探针结果。

AgentSpec:
name: recovery-verifier
mission: 执行允许的低风险动作语义，验证业务恢复，输出复盘要点和数据采集改进建议。
inputs:
- remediation plan from remediation-planner
- risk decision
- post-action metrics and synthetic probe results
skills:
- recovery-verify: 验证业务恢复、残余风险和回滚准备状态。
- data-advisor: 将缺失证据转化为后续遥测采集建议。
tool contracts:
- mock_config.rollback_config: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_config.rollback_config body {"target":"","key":"","value":""}
- mock_database.enable_read_cache: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_database.enable_read_cache body {"endpoint":""}
- mock_probe.check_endpoint: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_probe.check_endpoint body {"endpoint":""}
- mock_monitoring.query_metrics: POST http://172.18.0.1:18089/tools/{scenario_id}/mock_monitoring.query_metrics body {"phase":"after"}
output contract:
{
  "recovered": true,
  "executed_actions": [],
  "approval_actions": [],
  "verification": [],
  "postmortem_notes": [],
  "telemetry_advice": []
}

完成 recovery-verifier 创建后，请确认 4 个业务 Worker 都创建成功且可正常运行，再继续 Step 5。

============================================================
Step 5. 创建 Team: opspilot-zero-demo
============================================================

在确认以下 4 个业务 Worker 都创建成功且可正常运行后，再创建 Team：
1. alert-intake
2. rca-analyst
3. remediation-planner
4. recovery-verifier

请创建一个名为 opspilot-zero-demo 的 Team，包含以上 4 个业务 Worker。

Team 创建要求：
- 创建 Team 时，必须创建一个新的独立 Worker 作为 TeamLeader，名称必须是 opspilot-zero-demo-leader。
- 禁止把 alert-intake、rca-analyst、remediation-planner 或 recovery-verifier 直接指定为 leader。
- 4 个业务 Worker 只作为被 TeamLeader 调度的专业角色参与 Team，不承担 TeamLeader 身份。

请同时创建或确认该 Team 对应的 Matrix Team 房间，并在创建完成后告诉我房间名称或入口，以及需要 @ 的 team_leader_name。

团队运行规则：
- 使用 AgentTeams 当前配置的真实 LLM 完成推理和协作。
- manager 只负责创建和管理；事故任务由 opspilot-zero-demo 对应的 Team 房间接收，用户需要在消息开头 @<team_leader_name>，该 mention 应指向 opspilot-zero-demo-leader。
- 4 个业务 Worker 的 AgentSpec、Skill、工具契约都已在本消息中内联，不依赖 Worker 读取宿主机文件。
- 所有工具数据通过 HTTP mock 工具网关获取，基础地址为 http://172.18.0.1:18089。
- 收到事故任务后，由 TeamLeader 调度以下业务 Worker 协作：
  1. alert-intake 归并客诉、告警、指标，输出事故候选和影响面。
  2. rca-analyst 关联日志、Trace、配置变更、慢 SQL 和 Runbook，输出根因排序。
  3. remediation-planner 输出修复计划、验证计划、回滚点和风险审批策略。
  4. recovery-verifier 验证恢复结果，输出复盘和数据采集建议。
- 不要让用户运行 demo 脚本；用户只会给出故障现象、少量初始告警和 scenario_id。
- 每次只处理一则事故任务；处理完成后输出一份事故报告。
- 事故报告必须包含：影响范围、关键证据、根因结论、修复计划、审批项、恢复验证、后续数据采集建议。

全部创建完成后，请输出创建结果摘要，至少包含：
- 4 个业务 Worker 的创建状态和运行时类型。
- Team 创建时生成的独立 TeamLeader Worker 名称和运行时类型，必须单独列出 opspilot-zero-demo-leader。
- opspilot-zero-demo Team 的创建状态。
- TeamLeader 指定结果，必须显示 opspilot-zero-demo-leader 是 TeamLeader。
- Matrix 会话列表中名称以 Team 开头、对应 opspilot-zero-demo 的 Team 房间名称或入口。
- 需要在 Team 房间中 @ 的 team_leader_name，并说明它对应 opspilot-zero-demo-leader。
- 提醒用户后续事故任务必须进入 Team 房间后，通过 @<team_leader_name> 的消息发送，不要发送给 manager。
```

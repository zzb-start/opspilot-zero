# 多 Agent 闭环说明

> 本文件对照赛题 1.3 的八个环节，说明 OpsPilot Zero 如何完成端到端闭环，并逐一映射到 AgentTeams（Hiclaw）框架能力。

## 0. 核心设计原则

- **职责分离**：调查（RCA Analyst）、决策（Remediation Planner）、验证（Recovery Verifier）分离，避免「自己证明自己正确」。
- **五态状态机**：结论字段严格区分 `observed` / `inferred` / `proposed` / `executed` / `verified`，防止「建议」漂移成「已执行」。
- **证据链强制**：根因结论必须回到工具证据，无证据的结论标注为假设并降级置信度。

## 0. 闭环全景

```
任务输入 → 任务拆解 → 上下文传递 → 工具调用 → 结果验证 → 执行证据沉淀 → 审批与回滚 → 经验沉淀
   │           │            │            │            │              │              │            │
 Team房间    TeamLeader     Team/Worker    Skill+MCP    Recovery      Trace/Log      L2/L3审批    Registry/
 事故任务     任务分发       房间消息流      等价契约      Verifier      /Metrics      +回滚点     Runbook沉淀
```

## 1. 任务输入

- **形式**：用户在 Matrix Team 房间通过 `@<team_leader_name>` 下发事故任务，含 incident_id、scenario_id、故障现象与少量初始告警。
- **AgentTeams 映射**：Manager 房间负责 Agent/Team 生命周期；Team 房间作为业务任务入口，TeamLeader Worker 作为任务接收者。这一「管理面 / 任务面」分离正是 AgentTeams 房间模型的直接体现。

## 2. 任务拆解

- **形式**：TeamLeader 提取 incident_id/scenario_id，按「告警聚合 → 根因定位 → 修复规划 → 恢复验证」将任务串行拆解并分发到 4 个职能 Worker。
- **AgentTeams 映射**：TeamLeader 的角色编排能力（创建 Team 时生成独立 leader，调度专业 Worker）；任务拆解顺序固化在 `team_spec.json` 的 `creation_policy.order` 与 `workflow` 中。

## 3. 上下文传递

- **形式**：各 Agent 之间传递结构化中间产物——事故摘要（alert-intake）→ 根因候选+证据链（rca-analyst）→ 修复计划+风险分级（remediation-planner）→ 恢复结果+复盘要点（recovery-verifier）。
- **AgentTeams 映射**：Worker 房间与 Team 房间的消息流承担上下文传递；每个 Agent 的 Input/Output Contract 定义了传递 Schema，保证跨 Agent 上下文可解析、可追溯。

## 4. 工具调用

- **形式**：Agent 通过 Skill 封装能力，通过 HTTP 等价工具契约调用监控、日志、Trace、配置、数据库、探针、工单、Runbook 八类数据源。
- **AgentTeams 映射**：Worker 在 Docker 内通过 `POST /tools/{scenario_id}/{tool}.{fn}` 主动取证；工具地址由 manager 网络可达地址（gateway）注入创建消息，不依赖宿主机目录。

## 5. 结果验证

- **形式**：Recovery Verifier 执行 L0/L1 动作语义后，查询 after 指标（5xx、p99、连接池活跃比、慢 SQL 数）与探针结果，判定 `recovered` 与残余风险。
- **AgentTeams 映射**：验证步骤作为 `recovery-verify` Skill 的输出契约，验证结论回传给 TeamLeader 汇总进最终事故报告。

## 6. 执行证据沉淀

- **形式**：整个处置过程产生证据索引（evidence_refs）、工具调用记录、指标 before/after 对比、最终事故报告。
- **AgentTeams 映射**：Trace/Log/Metrics 由可观测体系（见文档 05）采集；AgentScope Studio 记录推理轨迹；证据索引贯穿各 Agent 输出契约。

## 7. 审批与回滚

- **形式**：`risk-guard` Skill 按 L0–L3 分级——L0/L1 进入自动执行语义；L2/L3 仅生成审批计划（`mock_ticket.create_approval_task`），并附回滚点与回滚触发条件。
- **AgentTeams 映射**：风险门控内化为 Skill 安全边界（risk-guard Guardrails），审批项作为工单工具的产物，天然支持人工确认、审计与回滚。

## 8. 经验沉淀

- **形式**：`data-advisor` Skill 将缺失证据转化为遥测采集建议；复盘要点与处置经验沉淀为 Runbook、Skill 版本，供后续事故复用。
- **AgentTeams 映射**：Skill/AgentSpec/TeamSpec 作为结构化资产发布到 Nacos AI Registry / AgentTeams Skill Registry，按版本（dev/stable/rollback）与标签动态加载。

## 9. 闭环完整性对照表

| 赛题环节 | 承担者 | 关键机制 | AgentTeams 能力 |
| --- | --- | --- | --- |
| 任务输入 | Team 房间 + TeamLeader | @mention 下发 | Matrix 房间模型 |
| 任务拆解 | TeamLeader | workflow 顺序分发 | Team/TeamLeader 角色编排 |
| 上下文传递 | 各 Agent | Input/Output Contract | Worker/Team 房间消息流 |
| 工具调用 | Skill + 等价契约 | HTTP 工具网关 | Worker 网络取证 |
| 结果验证 | Recovery Verifier | after 指标 + 探针 | Skill 输出契约 |
| 执行证据 | 各 Agent | evidence_refs + Trace | 可观测体系 |
| 审批回滚 | Risk Guard | L0–L3 门控 | Skill 安全边界 |
| 经验沉淀 | data-advisor + Registry | Runbook/Skill 版本化 | Nacos AI Registry |

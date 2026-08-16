# OpsPilot Zero —— 基于 AgentTeams 的零人工运维多 Agent 闭环

面向 GOAI「零人工运维」赛题的完整工程实现。以 AgentTeams（Hiclaw）为协同底座，构建覆盖「告警聚合 → 根因定位 → 修复执行 → 恢复验证 → 事故复盘」的多 Agent 闭环。

## Demo 演示与运行证据

### 在线 Demo（AgentTeams 聊天界面）

- **Demo 入口**：<https://8cf9090ae5fd45e5bd076467a93c330d--18088.ap-shanghai2.cloudstudio.club/>
- **登录端点**：<https://8cf9090ae5fd45e5bd076467a93c330d--18080.ap-shanghai2.cloudstudio.club>

> 使用 admin 账号登录后，在 Team 房间 @ `opspilot-zero-demo-leader` 下发事故任务（incident_id + scenario_id），即可触发 5 个 Agent（1 TeamLeader + 4 业务 Worker）的端到端协作闭环。

### REST API Demo（Web API）

- **健康检查**：<https://8cf9090ae5fd45e5bd076467a93c330d--18090.ap-shanghai2.cloudstudio.club/health>

```bash
# 触发事故处置闭环（返回五态状态机贯穿的完整报告）
curl -X POST https://8cf9090ae5fd45e5bd076467a93c330d--18090.ap-shanghai2.cloudstudio.club/incidents \
  -H 'Content-Type: application/json' \
  -d '{"scenario_id":"db_pool_exhausted"}'
```

### 已跑通的运行证据（无需登录即可查看）

真实 AgentTeams 环境中 INC-1001（连接池耗尽）事故的完整处置闭环：

- **证据文档**：[docs/07-运行证据记录.md](docs/07-运行证据记录.md) —— 5 Worker 状态、DAG 四节点闭环、根因置信度排序、指标恢复对比
- **证据图**：[docs/run-evidence/](docs/run-evidence/) —— 4 张基于真实运行数据绘制的可视化证据图
- **方案 PPT**：[docs/OpsPilot-Zero-方案.pptx](docs/OpsPilot-Zero-方案.pptx) —— 21 页，含运行证据页

**闭环结果摘要**（INC-1001）：

| 环节 | 产出 |
| --- | --- |
| 告警归并 | 单一事故候选：配置变更 `db.pool.maxSize 50→8` 致连接池耗尽 |
| 根因分析 | 置信度 0.92 + 7 候选排序 + 排除性证据 |
| 修复规划 | L1 自动回滚执行 + L2 审批任务 + 三级回滚点 |
| 恢复验证 | 5xx 18.4%→0.3%、p99 6800→420ms、连接池 0.99→0.46 |

## 项目组成

| 目录/文件 | 说明 |
| --- | --- |
| `engine/` | 可独立运行的多 Agent 协同引擎（4 业务 Agent + TeamLeader + 可插拔 LLM + Web API） |
| `agents/` | 4 个业务 Agent 的 AgentSpec（身份/职责/Skill 绑定） |
| `skills/` | 7 个 Skill 定义（告警归并/根因分析/修复规划/风险门控/恢复验证等） |
| `scenarios/` | 2 个 mock 故障场景数据（连接池耗尽 / 慢 SQL 降级） |
| `tools/` | HTTP mock 工具网关 + 工具契约目录 + Matrix 客户端 + 演示编排脚本 |
| `at/` | AgentTeams 对接材料（创建消息/运行手册/team spec） |
| `docs/` | 全套方案材料（作品简介/Agent Identity/闭环说明/Skill 清单/工具链说明/运行证据/PPT） |
| `run_demo.sh` | 一键运行脚本 |

## 关键设计

1. **五态状态机**：`observed → inferred → proposed → executed → verified`，从协议层防止结论漂移。
2. **风险分级**：L0 只读 / L1 可逆自动执行 / L2 灰度审批 / L3 破坏性永不自动执行。
3. **职责分离**：调查（RCA）、决策（Planner）、验证（Verifier）由不同 Agent 承担。
4. **证据驱动**：根因结论强制多源证据交叉验证 + 置信度量化 + 排除性证据。
5. **可插拔 LLM**：支持真实 OpenAI 兼容模型（deepseek-v4-flash / minimax-m3 等）+ 本地确定性模拟双模式。

## 快速开始

### 方式一：本地引擎（零依赖，跑通全闭环）

```bash
cd <项目根>
python3 engine/main.py --scenario db_pool_exhausted --incident INC-1001
python3 engine/main.py --scenario slow_sql_degradation --incident INC-1002
bash run_demo.sh                        # 两个场景全跑
python3 engine/main.py --list-scenarios # 列出场景
```

### 方式二：接真实 LLM（openai 兼容）

```bash
export OPSPILOT_LLM_MODE=openai
export OPSPILOT_LLM_BASE_URL=https://api.minimax.chat/v1
export OPSPILOT_LLM_API_KEY=sk-xxx
export OPSPILOT_LLM_MODEL=minimax-m3
python3 engine/main.py --scenario db_pool_exhausted
```

### 方式三：Web API（供外部系统调用）

```bash
python3 engine/api.py --port 18090
# GET  /health      健康检查
# POST /incidents   触发事故处置闭环
# POST /agentteams/agents  列出 AgentTeams 运行时 agent
```

### 方式四：完整 AgentTeams 部署

完整运行手册见 [at/AGENTTEAMS_RUNBOOK.md](at/AGENTTEAMS_RUNBOOK.md)。

## 运行证据

真实 AgentTeams 环境中 INC-1001 事故处置的完整闭环证据见 [docs/07-运行证据记录.md](docs/07-运行证据记录.md)，可视化证据图见 [docs/run-evidence/](docs/run-evidence/)。

## Demo 要证明什么

1. AgentTeams 可以创建并管理 4 个职责明确的业务 LLM Agent，并在创建 Team 时生成 1 个独立 TeamLeader Worker。
2. Worker 在 Docker 中也能通过 HTTP 工具网关主动取证，不依赖宿主机目录。
3. 两个 mock 故障分两次独立处理，贴近真实生产事故节奏。
4. 低风险动作进入自动化执行语义，高风险动作只生成审批计划。

## Demo 场景

| 场景 ID | 故障类型 | 预期处置 |
| --- | --- | --- |
| `db_pool_exhausted` | `db.pool.maxSize` 从 `50` 改成 `8`，导致订单服务连接池打满 | 定位配置变更、连接池超时日志和 Trace，给出 L1 回滚动作 |
| `slow_sql_degradation` | 订单历史慢 SQL 扫描过多行，拖慢系统 | 定位慢 SQL 和活动配置变更，给出读缓存缓解，并将建索引标记为 L3 审批项 |

## 核心 Agent

| Agent | 作用 | 关键 Skill | 工具 |
| --- | --- | --- | --- |
| OpsPilot TeamLeader | 创建 Team 时由 manager 生成的独立 Worker，名称固定为 `opspilot-zero-demo-leader` | 由 manager 创建 | 无直接工具调用 |
| Alert Intake | 聚合客诉、初始告警和指标 | `alert-fusion`, `impact-mapping` | `mock_monitoring`, `mock_ticket` |
| RCA Analyst | 关联日志、Trace、配置变更、慢 SQL 和 Runbook | `log-trace-rca`, `data-advisor` | `mock_logs`, `mock_traces`, `mock_config`, `mock_database`, `mock_runbook` |
| Remediation Planner | 生成修复、验证、回滚计划和风险分级 | `remediation-plan`, `risk-guard` | `mock_config`, `mock_database`, `mock_ticket` |
| Recovery Verifier | 执行低风险动作语义并验证恢复 | `recovery-verify`, `data-advisor` | `mock_probe`, `mock_monitoring`, `mock_config`, `mock_database` |

## 最短运行流程

1. 启动 mock 工具网关：

```bash
cd <DEMO_DIR>
python3 tools/mock_tool_server.py --host 0.0.0.0 --port 18089
```

2. 安装 AgentTeams，并按安装器引导完成 LLM/API Key/端口/运行时配置：

```bash
bash <(curl -sSL https://higress.ai/hiclaw/install.sh)
```

3. 找到 Docker 容器访问工具网关的地址：

```bash
docker inspect -f '{{range .NetworkSettings.Networks}}{{println .Gateway}}{{end}}' hiclaw-manager
docker exec -it hiclaw-manager curl http://<GATEWAY_IP>:18089/health
```

如果 manager 容器名不是 `hiclaw-manager`，按运行手册第 4 步先确认实际容器名。

4. 在 Element Web 打开 `manager` 房间，把 [at/create_agents_messages.md](at/create_agents_messages.md) 里的 `<MOCK_TOOL_BASE_URL>` 替换成 `http://<GATEWAY_IP>:18089` 后，将完整创建请求复制给 `manager`。创建请求已要求所有 Worker 使用 `qwenpow`（`copow`/`QwenPaw`）运行时，并由 `manager` 严格串行创建 4 个业务 Worker；创建 Team 时再生成独立 TeamLeader Worker `opspilot-zero-demo-leader`。

5. 在 Element Web/Matrix 会话列表中找到名称以 `Team` 开头、对应 `opspilot-zero-demo` 的 Team 房间。进入房间后，在输入框先 `@<team_leader_name>` 选中带 leader 名字的成员，再把 [at/run_demo_task_message.md](at/run_demo_task_message.md) 中的第一条事故任务复制到这条 @ 消息里发送；等报告输出完成后，再用同样方式发送第二条。事故任务不要发给 `manager`。

## 后续替换点

| 当前内容 | 后续替换方向 |
| --- | --- |
| HTTP mock 工具网关 | 真实 MCP Server 或 Higress MCP 代理 |
| `scenarios/*.json` | 真实监控、日志、Trace、配置、SQL、工单数据源 |
| 4 个业务 Worker 的内联 AgentSpec/Skill | Nacos AI Registry 中的 Prompt、Skill、AgentSpec、AgentTeam Spec |
| `skills/*/SKILL.md` 评审材料 | 发布到 Nacos AI Registry 或 AgentTeams Skill Registry，由 Worker 按版本/标签动态加载 |

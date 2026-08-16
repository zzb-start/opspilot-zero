# OpsPilot Zero 可执行引擎

本目录是 OpsPilot Zero 的**可独立运行的多 Agent 协同引擎**，将赛题要求的「告警聚合 → 根因定位 → 修复执行 → 恢复验证 → 事故复盘」闭环以代码落地，不依赖外部 AgentTeams 部署即可跑通全流程。

## 架构

```
engine/
├── llm.py                  # 可插拔 LLM 适配层（mock 本地模拟 / openai 兼容接口）
├── tools_client.py         # 工具客户端（local 进程内 / http 网关两种后端）
├── agents.py               # 4 个业务 Agent 的可执行引擎（含五态状态机 + 风险闸门）
├── orchestrator.py         # TeamLeader 编排器（任务拆解 → 串行调度 → 报告汇总）
├── agentteams_adapter.py   # AgentTeams 对接层（copaw agents chat / task）
├── api.py                  # Web API（FastAPI，供外部系统调用）
└── main.py                 # CLI 入口
```

## 与 AgentTeams 的映射

本引擎是对 AgentTeams（Hiclaw）协作语义的确定性实现，两者可互换：

| AgentTeams 能力 | 本引擎对应实现 |
| --- | --- |
| Manager 治理 / TeamLeader 调度 | `orchestrator.TeamLeader.dispatch()` |
| Matrix 房间上下文传递 | `Input/Output Contract`（结构化中间产物） |
| Worker 串行创建 | `self.agents` 按序调用 |
| Skill 能力抽象 | `agents.py` 中各 Agent 的确定性方法 |
| 工具调用 | `tools_client`（local / http 双后端） |
| 状态追踪 | `state_trace` 列表 |

## 快速开始

零依赖跑通全闭环（本地 mock 模式，无需 API Key）：

```bash
cd <项目根>
python3 engine/main.py --scenario db_pool_exhausted --incident INC-1001
python3 engine/main.py --scenario slow_sql_degradation --incident INC-1002
```

列出场景：

```bash
python3 engine/main.py --list-scenarios
```

JSON 输出完整报告：

```bash
python3 engine/main.py --scenario db_pool_exhausted --json
```

## 接入真实 LLM（openai 兼容）

```bash
export OPSPILOT_LLM_MODE=openai
export OPSPILOT_LLM_BASE_URL=https://api.deepseek.com/v1
export OPSPILOT_LLM_API_KEY=sk-xxx
export OPSPILOT_LLM_MODEL=deepseek-chat
python3 engine/main.py --scenario db_pool_exhausted
```

## 对接 AgentTeams Docker 场景（HTTP 工具网关）

当 Agent 运行在 Docker 中、需通过 HTTP 访问工具网关时：

```bash
# 1. 启动工具网关
python3 tools/mock_tool_server.py --host 0.0.0.0 --port 18089

# 2. 引擎通过 HTTP 调用工具
export OPSPILOT_TOOL_BACKEND=http
export OPSPILOT_TOOL_BASE_URL=http://127.0.0.1:18089
python3 engine/main.py --scenario db_pool_exhausted
```

## Web API（供外部系统调用）

启动：

```bash
python3 engine/api.py --host 0.0.0.0 --port 18090
```

接口：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| GET | `/scenarios` | 列出可用场景 |
| GET | `/agents` | 4 个业务 Agent 的 identity 清单 |
| POST | `/incidents` | 创建事故任务，触发完整闭环 |
| GET | `/incidents/{id}` | 查询事故处置状态 |
| POST | `/agentteams/agents` | 列出 AgentTeams 运行时中的 agent |
| POST | `/agentteams/chat` | agent 间通信（对接已部署 AgentTeams） |

示例：

```bash
# 触发事故处置闭环
curl -X POST http://127.0.0.1:18090/incidents \
  -H 'Content-Type: application/json' \
  -d '{"scenario_id":"db_pool_exhausted"}'

# 查看 AgentTeams 中已配置的 agent
curl -X POST http://127.0.0.1:18090/agentteams/agents
```

## 对接已部署的 AgentTeams

本引擎通过 `agentteams_adapter.py` 桥接已部署的 AgentTeams（CoPaw/QwenPaw 运行时）：

- `copaw agents list` → 发现 agent（结构化返回）
- `copaw agents chat` → agent 间双向通信（对应 multi_agent_collaboration skill）
- `copaw task` → headless 执行单 agent 任务

环境变量：

```bash
export AGENTTEAMS_MODE=docker                    # docker exec 调用（默认）
export AGENTTEAMS_MANAGER_CONTAINER=agentteams-manager  # manager 容器名
```

## 关键设计验证点

运行 `slow_sql_degradation` 场景可验证：

1. **五态状态机**：`observed`（告警/日志）→ `inferred`（根因）→ `proposed`（计划）→ `executed`（读缓存）→ `verified`（恢复）
2. **风险闸门**：L1 读缓存自动执行；L3 建索引只生成审批工单，**绝不自动执行**
3. **职责分离**：4 个 Agent 各司其职，串行调度，状态可追踪
4. **证据链**：根因结论附完整证据 + 置信度 + 缺失证据清单

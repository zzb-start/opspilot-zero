# AgentTeams LLM 上游修复记录

> 本文档记录 AgentTeams 部署中「manager 调用模型报 503」问题的完整排查与修复过程，作为「工程落地与安全可审计」章节的实证材料。

## 1. 问题现象

在 Element Web 中向 `manager` 发送消息后，manager 调用模型失败：

```
Error occurred during execution of model: deepseek-v4-flash
Details: /tmp/copaw_query_error_xxx.json
```

底层异常：`openai.InternalServerError: Error code: 503`

## 2. 排查链路（自顶向下）

```
Matrix 消息 → manager agent → AI 网关(agentteams-controller:8080)
  → Higress AI 路由(default-ai-route) → LLM provider(openai-compat)
  → Envoy upstream cluster → 真实 LLM 服务
```

### 2.1 定位 503 来源

Higress gateway 日志：

```json
"response_code": "503",
"response_code_details": "cluster_not_found",
"route_name": "ai-route-default-ai-route.internal",
"upstream_cluster": "-"
```

结论：请求已到达 AI 路由，但路由无法找到对应的 Envoy upstream cluster。

### 2.2 对比 Envoy cluster 与 route 引用

- Envoy 实际 cluster：`outbound|80||llm-openai-compat.internal.static`
- Route 引用的 cluster：`outbound|3000||llm-openai-compat.internal`

三处不匹配：
1. 端口：`80` vs `3000`
2. 后缀：`.static` vs 无后缀
3. 服务名引用方式不一致

### 2.3 根因

LLM provider `openai-compat` 的 `rawConfigs` 同时配置了：
- `openaiCustomServiceName: "openai-compat.dns"`（不可解析的 DNS，且与 service-source 名不一致）
- `openaiCustomServicePort: 3000`（与 service-source 的 `port: 80` 不一致）

Higress 优先用 `openaiCustomServiceName` 生成 Envoy cluster，但该 DNS 名无法解析，导致 cluster 与 route 引用错位。

## 3. 修复方案

**关键修复**：删除 provider `rawConfigs` 中的 `openaiCustomServiceName` 和 `openaiCustomServicePort` 字段，只保留 `openaiCustomUrl`（直接指向真实 LLM 服务的 URL）。

修复后 Higress 直接使用 `openaiCustomUrl` 作为 upstream，不再依赖有 bug 的 service-source 映射。

### 修复命令（Higress Console API）

```bash
curl -X PUT "http://<console>:8001/v1/ai/providers/openai-compat" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "openai-compat",
    "type": "openai",
    "protocol": "openai/v1",
    "tokens": ["<api-key>"],
    "rawConfigs": {
      "apiTokens": ["<api-key>"],
      "protocol": "openai",
      "openaiCustomUrl": "http://<real-llm-host>:3000/v1",
      "agentteamsMode": true,
      "id": "openai-compat",
      "type": "openai"
    }
  }'
```

## 4. 修复验证

修复前：`HTTP 503`（cluster_not_found）

修复后：`HTTP 200`，模型 `deepseek-v4-flash` 正常返回：

```json
{
  "model": "deepseek-v4-flash",
  "choices": [{"message": {"content": "我是 DeepSeek..."}}]
}
```

## 5. 经验沉淀

1. **Higress AI provider 的 service-source 命名约定**：静态服务会加 `.static` 后缀，且端口以 service-source 的 `port` 为准；当 provider 声明了 `openaiCustomServiceName` 时，必须与 service-source 名完全一致，否则 cluster 引用错位。
2. **`openaiCustomUrl` 是最简路径**：对于外部 OpenAI 兼容服务，直接用 `openaiCustomUrl` 指向真实 URL 即可，避免 service-source 映射的复杂性。
3. **排查方法**：`cluster_not_found` 时，对比 Envoy `config_dump` 中的 route cluster 引用 与 `/clusters` 中的实际 cluster 名，能快速定位命名错位。
4. **可观测价值**：Higress gateway 的访问日志（含 `response_code_details`、`upstream_cluster`）是定位网关问题的关键证据。

## 6. 与赛题的关联

本修复过程完整体现了赛题要求的：
- **可观测**：通过 gateway 日志 + Envoy config_dump 定位问题
- **可审计**：每一步排查都有明确证据（日志字段、cluster 名对比）
- **可替换性**：LLM 上游可替换（deepseek-v4-flash / minimax-m3 等），契约（OpenAI 兼容）稳定

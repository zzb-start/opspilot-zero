# -*- coding: utf-8 -*-
"""可插拔 LLM 适配层。

支持两种模式：
  1. `mock`   —— 本地确定性模拟（零依赖，无 API Key 也能跑通全闭环）
  2. `openai` —— OpenAI 兼容接口（deepseek/qwen/glm 等，需 API Key）

通过环境变量选择：
  OPSPILOT_LLM_MODE=mock|openai
  OPSPILOT_LLM_BASE_URL=https://api.deepseek.com/v1
  OPSPILOT_LLM_API_KEY=sk-...
  OPSPILOT_LLM_MODEL=deepseek-chat
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional


class LLMError(RuntimeError):
    pass


def _strip_reasoning(content: str) -> str:
    """过滤推理模型（如 MiniMax M3）返回的 <think>...</think> 思维链内容。"""
    import re
    # 去掉 <think>...</think> 块及其前后空白
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
    return content.strip()


class BaseLLM:
    """LLM 统一接口：给定结构化提示，返回结构化文本。"""

    mode = "base"

    def complete(self, system: str, user: str, json_schema_hint: Optional[Dict] = None) -> str:
        raise NotImplementedError


class MockLLM(BaseLLM):
    """本地确定性模拟：不做真正推理，而是把「系统指令 + 用户输入」原样回传，
    并附带一个标记，让上层引擎可以据此做确定性编排。

    这样即使没有真实 LLM，闭环依然能跑通并产出结构化结果。
    """

    mode = "mock"

    def complete(self, system: str, user: str, json_schema_hint: Optional[Dict] = None) -> str:
        payload = {
            "mode": "mock",
            "system": system,
            "user": user,
        }
        if json_schema_hint:
            payload["json_schema_hint"] = json_schema_hint
        return json.dumps(payload, ensure_ascii=False)


class OpenAICompatLLM(BaseLLM):
    """OpenAI 兼容接口（deepseek / qwen / glm 等）。"""

    mode = "openai"

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:  # pragma: no cover
                raise LLMError("缺少 openai 依赖，请安装: pip install openai") from exc
            self._client = OpenAI(base_url=self.base_url, api_key=self.api_key, timeout=self.timeout)
        return self._client

    def complete(self, system: str, user: str, json_schema_hint: Optional[Dict] = None) -> str:
        client = self._get_client()
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
        }
        if json_schema_hint:
            kwargs["response_format"] = {"type": "json_object"}
        try:
            resp = client.chat.completions.create(**kwargs)
            content = resp.choices[0].message.content or ""
        except Exception as exc:  # noqa: BLE001
            raise LLMError(f"LLM 调用失败: {exc}") from exc
        return _strip_reasoning(content)


def build_llm() -> BaseLLM:
    """根据环境变量构建 LLM 适配器。默认 mock 模式（零依赖可跑通）。"""
    mode = os.environ.get("OPSPILOT_LLM_MODE", "mock").strip().lower()
    if mode == "openai":
        base_url = os.environ.get("OPSPILOT_LLM_BASE_URL", "")
        api_key = os.environ.get("OPSPILOT_LLM_API_KEY", "")
        model = os.environ.get("OPSPILOT_LLM_MODEL", "deepseek-chat")
        if not base_url or not api_key:
            raise LLMError(
                "openai 模式需要设置 OPSPILOT_LLM_BASE_URL 和 OPSPILOT_LLM_API_KEY"
            )
        return OpenAICompatLLM(base_url, api_key, model)
    return MockLLM()

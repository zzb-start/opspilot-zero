# -*- coding: utf-8 -*-
"""AgentTeams 对接层。

将本地引擎与已部署的 AgentTeams（CoPaw/QwenPaw 运行时）桥接：

1. `AgentTeamsRuntime` —— 封装对 AgentTeams 的调用：
   - 通过 `copaw agents list` 发现 agent
   - 通过 `copaw agents chat` 实现 agent 间双向通信（对应 /api/agent/process）
   - 通过 `copaw task` headless 执行单 agent 任务

2. `CopawWorkerAdapter` —— 把本地引擎的 4 个业务 Agent 暴露为可被
   AgentTeams 调用的 worker（通过 /api/agent/process 协议）。

环境变量：
  AGENTTEAMS_MODE=docker|native   默认 docker（通过 docker exec 调用 manager 容器）
  AGENTTEAMS_MANAGER_CONTAINER=agentteams-manager
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Any, Dict, List, Optional


class AgentTeamsError(RuntimeError):
    pass


class AgentTeamsRuntime:
    """AgentTeams 运行时封装（通过 docker exec 或本地 copaw CLI）。"""

    def __init__(
        self,
        mode: Optional[str] = None,
        container: Optional[str] = None,
    ):
        self.mode = mode or os.environ.get("AGENTTEAMS_MODE", "docker").strip().lower()
        self.container = container or os.environ.get(
            "AGENTTEAMS_MANAGER_CONTAINER", "agentteams-manager"
        )

    def _copaw(self, *args: str) -> str:
        """执行 copaw 命令，返回 stdout。"""
        if self.mode == "docker":
            cmd = ["docker", "exec", self.container, "copaw", *args]
        else:
            cmd = ["copaw", *args]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=300
            )
        except FileNotFoundError as exc:
            raise AgentTeamsError(
                f"copaw/docker 不可用: {exc}. 请确认 AgentTeams 已部署，或设置 AGENTTEAMS_MODE 环境变量。"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise AgentTeamsError(f"copaw 命令超时: {' '.join(args)}") from exc
        if proc.returncode != 0:
            raise AgentTeamsError(
                f"copaw 命令失败 ({' '.join(args)}): {proc.stderr.strip()}"
            )
        return proc.stdout

    def list_agents(self) -> List[Dict[str, Any]]:
        """列出 AgentTeams 中已配置的 agent（返回结构化清单）。"""
        out = self._copaw("agents", "list")
        # copaw agents list 输出可能为 JSON 或纯文本，兼容两种
        try:
            data = json.loads(out)
            if isinstance(data, dict) and "agents" in data:
                return data["agents"]
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
        agents = [ln.strip() for ln in out.splitlines() if ln.strip()]
        return [{"id": a} for a in agents]

    def chat(
        self,
        from_agent: str,
        to_agent: str,
        text: str,
        session_id: Optional[str] = None,
        background: bool = False,
    ) -> Dict[str, Any]:
        """agent 间双向通信（对应 multi_agent_collaboration skill）。"""
        args = ["agents", "chat", "--from-agent", from_agent, "--to-agent", to_agent]
        if session_id:
            args += ["--session-id", session_id]
        if background:
            args += ["--background"]
        args += ["--text", text]
        out = self._copaw(*args)
        return {"raw_output": out, "from": from_agent, "to": to_agent}

    def run_task(
        self,
        instruction: str,
        model: Optional[str] = None,
        skills_dir: Optional[str] = None,
        output_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        """headless 执行单 agent 任务（copaw task）。"""
        args = ["task", "--instruction", instruction]
        if model:
            args += ["--model", model]
        if skills_dir:
            args += ["--skills-dir", skills_dir]
        if output_dir:
            args += ["--output-dir", output_dir]
        out = self._copaw(*args)
        result: Dict[str, Any] = {"raw_output": out}
        if output_dir:
            result_path = os.path.join(output_dir, "result.json")
            if os.path.exists(result_path):
                try:
                    with open(result_path, "r", encoding="utf-8") as f:
                        result["result"] = json.load(f)
                except (json.JSONDecodeError, OSError):
                    pass
        return result


class CopawWorkerAdapter:
    """把本地引擎的某个 Agent 暴露为 AgentTeams worker 语义。

    对应 AgentTeams 的 worker 概念：有 agent.json（身份）、SOUL/HEARTBEAT/TOOLS、
    skills、sessions。本适配器提供等价的注册信息，供 AgentTeams 编排时识别。
    """

    def __init__(self, agent_id: str, name: str, mission: str, skills: List[str], tools: List[str]):
        self.agent_id = agent_id
        self.name = name
        self.mission = mission
        self.skills = skills
        self.tools = tools

    def agent_manifest(self) -> Dict[str, Any]:
        """生成与 AgentTeams worker 等价的 agent.json 清单。"""
        return {
            "id": self.agent_id,
            "name": self.name,
            "description": self.mission,
            "skills": self.skills,
            "tools": self.tools,
            "runtime": "opspilot-zero-engine",
        }


def build_agentteams_runtime() -> AgentTeamsRuntime:
    return AgentTeamsRuntime()

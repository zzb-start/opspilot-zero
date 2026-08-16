# -*- coding: utf-8 -*-
"""编程式驱动 AgentTeams 完整 demo 流程。

流程：
  1. 向 manager 房间发送创建 4 业务 Worker + Team 的指令
  2. 轮询等待 manager 完成创建并输出摘要
  3. 记录完整对话到日志文件（作为运行证据）
  4. 发送两起事故任务到 Team 房间

用法：
  python3 tools/run_agentteams_demo.py create    # 创建 worker + team
  python3 tools/run_agentteams_demo.py task1     # 发送事故 1
  python3 tools/run_agentteams_demo.py task2     # 发送事故 2
  python3 tools/run_agentteams_demo.py status    # 查看 manager 最近回复
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matrix_client import (
    ACCESS_TOKEN,
    ADMIN_USER,
    MANAGER_ROOM,
    MANAGER_USER,
    get_recent_messages,
    matrix_call,
    send_message,
)

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
LOG_DIR = os.path.join(PROJECT, "docs", "run-evidence")
os.makedirs(LOG_DIR, exist_ok=True)

TOOL_BASE = "http://172.18.0.1:18089"  # manager 容器可访问的工具网关地址


def read_creation_message():
    """读取创建消息，替换工具网关地址。"""
    path = os.path.join(PROJECT, "at", "create_agents_messages.md")
    with open(path, encoding="utf-8") as f:
        content = f.read()
    # 提取 "复制到 Manager 的完整创建请求" 段落中的 ```text 代码块
    start = content.find("## 复制到 Manager 的完整创建请求")
    block_start = content.find("```text", start)
    block_start = content.find("\n", block_start) + 1
    block_end = content.find("```", block_start)
    msg = content[block_start:block_end].strip()
    # 替换工具网关地址（文档里默认已是 172.18.0.1:18089，这里确保一致）
    msg = msg.replace("http://172.18.0.1:18089", TOOL_BASE)
    return msg


def read_task_message(n):
    path = os.path.join(PROJECT, "at", "run_demo_task_message.md")
    with open(path, encoding="utf-8") as f:
        content = f.read()
    if n == 1:
        start = content.find("## 第一次任务")
        end = content.find("## 第二次任务")
    else:
        start = content.find("## 第二次任务")
        end = len(content)
    block_start = content.find("```text", start)
    block_start = content.find("\n", block_start) + 1
    block_end = content.find("```", block_start)
    return content[block_start:block_end].strip()


def log(prefix, text):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {prefix}: {text}"
    print(line)
    with open(os.path.join(LOG_DIR, "demo-run.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def create():
    msg = read_creation_message()
    log("SEND", "向 manager 发送创建指令（长度 %d）" % len(msg))
    send_message(MANAGER_ROOM, msg, mention=MANAGER_USER)
    log("SENT", "创建指令已发送，等待 manager 处理...")
    print("创建指令已发送。可用 `python3 tools/run_agentteams_demo.py status` 查看进度。")


# Team 房间（manager 已验证）
TEAM_ROOM = "!PbiS9vBX4G0iPTXB89:matrix-local.agentteams.io:18080"
LEADER_ID = "@opspilot-zero-demo-leader:matrix-local.agentteams.io:18080"


def task(n):
    msg = read_task_message(n)
    # 去掉消息里的 "@<team_leader_name>" 占位符（mention 通过参数传递）
    msg = msg.replace("@<team_leader_name>", "").strip()
    log("SEND", f"向 Team 房间发送事故任务 {n} (incident INC-100{n})")
    send_message(TEAM_ROOM, msg, mention=LEADER_ID)
    log("SENT", f"事故任务 {n} 已发送")


def status():
    msgs = get_recent_messages(MANAGER_ROOM, limit=15)
    for ev in reversed(msgs.get("chunk", [])):
        if ev.get("type") != "m.room.message":
            continue
        sender = ev.get("sender", "")
        body = ev.get("content", {}).get("body", "")
        who = "admin" if sender == ADMIN_USER else "manager"
        print(f"--- {who} ---")
        print(body[:2000])
        print()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "create":
        create()
    elif cmd in ("task1", "task2"):
        task(int(cmd[-1]))
    elif cmd == "status":
        status()
    else:
        print(__doc__)

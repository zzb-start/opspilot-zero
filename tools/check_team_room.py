# -*- coding: utf-8 -*-
"""查看 Team 房间的最近消息（事故处置进度）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matrix_client import get_recent_messages

TEAM_ROOM = "!PbiS9vBX4G0iPTXB89:matrix-local.agentteams.io:18080"


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    msgs = get_recent_messages(TEAM_ROOM, limit=limit)
    for ev in reversed(msgs.get("chunk", [])):
        if ev.get("type") != "m.room.message":
            continue
        sender = ev.get("sender", "").split(":")[0].lstrip("@")
        body = ev.get("content", {}).get("body", "")
        print(f"--- {sender} ---")
        print(body[:1500])
        print()


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""通过 Matrix 客户端 API 驱动 AgentTeams 的 admin ↔ manager 交互。

用于编程式向 manager 房间发送创建/任务消息，并轮询读取 manager 的回复。
"""
import json
import os
import time
import urllib.request

HOMESERVER = os.environ.get("OPSPILOT_MATRIX_HOMESERVER", "http://127.0.0.1:18080")
ACCESS_TOKEN = os.environ.get("OPSPILOT_MATRIX_ACCESS_TOKEN", "")
MANAGER_ROOM = os.environ.get("OPSPILOT_MATRIX_MANAGER_ROOM", "!1EwtbTxDl3m8xsYuAM:matrix-local.agentteams.io:18080")
ADMIN_USER = "@admin:matrix-local.agentteams.io:18080"
MANAGER_USER = "@manager:matrix-local.agentteams.io:18080"


def matrix_call(method, path, body=None):
    url = HOMESERVER + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + ACCESS_TOKEN)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def send_message(room_id, text, mention=None):
    """发送文本消息到房间。mention 为要 @ 的用户完整 id。"""
    body = {"msgtype": "m.text", "body": text}
    if mention:
        body["m.mentions"] = {"user_ids": [mention]}
        # 在 body 开头加 mention（Matrix 用 <a href> 或纯文本 mention）
        body["format"] = "org.matrix.custom.html"
        body["formatted_body"] = (
            f'<a href="https://matrix.to/#/{mention}">{mention}</a> {text}'
        )
    txn = "opspilot-%d" % int(time.time() * 1000)
    return matrix_call(
        "PUT", f"/_matrix/client/v3/rooms/{room_id}/send/m.room.message/{txn}", body
    )


def get_recent_messages(room_id, limit=30):
    """读取房间最近消息。"""
    return matrix_call(
        "GET",
        f"/_matrix/client/v3/rooms/{room_id}/messages?dir=b&limit={limit}",
    )


def wait_manager_reply(room_id, sent_ts_ms, timeout=600, poll=10):
    """轮询等待 manager 的新回复（在 sent_ts_ms 之后、由 manager 发送的消息）。"""
    deadline = time.time() + timeout
    seen = set()
    while time.time() < deadline:
        msgs = get_recent_messages(room_id, limit=50)
        for ev in msgs.get("chunk", []):
            if ev.get("type") != "m.room.message":
                continue
            sender = ev.get("sender", "")
            ts = ev.get("origin_server_ts", 0)
            if sender == ADMIN_USER or ts <= sent_ts_ms:
                continue
            body = ev.get("content", {}).get("body", "")
            eid = ev.get("event_id")
            if eid and eid not in seen:
                seen.add(eid)
                yield body
        time.sleep(poll)


if __name__ == "__main__":
    # 简单自测：打印 manager 房间最近消息
    msgs = get_recent_messages(MANAGER_ROOM, limit=10)
    for ev in msgs.get("chunk", []):
        if ev.get("type") == "m.room.message":
            print(ev.get("sender"), ":", ev.get("content", {}).get("body", "")[:200])

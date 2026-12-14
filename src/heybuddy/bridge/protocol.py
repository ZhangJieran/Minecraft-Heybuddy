"""WebSocket 通信协议定义（Python 侧的唯一消息格式约定处）。

Python 与 Node 两端各自独立实现，但都遵循这份 JSON 信封格式：

    {
        "type": "<消息类型>",
        "id": "<唯一消息 ID>",
        "timestamp": 1730000000,
        "payload": {}
    }

消息类型与方向：
    tool_call      Python -> Node   请求执行一个游戏操作
    tool_result    Node   -> Python 工具执行结果（携带对应 tool_call 的 id）
    event          Node   -> Python 游戏事件推送（聊天指令 / 世界摘要）
    state_change   Python -> Node   声明 agent 状态（WAITING/ACTING/FREE），用于控节流
    ping / pong    双向            心跳保活
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

# 消息类型常量
TYPE_TOOL_CALL = "tool_call"
TYPE_TOOL_RESULT = "tool_result"
TYPE_EVENT = "event"
TYPE_STATE_CHANGE = "state_change"
TYPE_PING = "ping"
TYPE_PONG = "pong"

# agent 状态常量（与 Agent.md 定义一致）
STATE_WAITING = "WAITING"
STATE_ACTING = "ACTING"
STATE_FREE = "FREE"


def make_envelope(msg_type: str, payload: Any, msg_id: str | None = None) -> dict:
    """构造一条标准消息信封。"""
    return {
        "type": msg_type,
        "id": msg_id or uuid.uuid4().hex,
        "timestamp": int(time.time()),
        "payload": payload,
    }


def encode(envelope: dict) -> str:
    """把信封序列化为 JSON 文本（保留中文，不转义）。"""
    return json.dumps(envelope, ensure_ascii=False)


def decode(text: str) -> dict:
    """把 JSON 文本解析为信封字典。"""
    return json.loads(text)

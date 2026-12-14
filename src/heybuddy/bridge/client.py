"""WebSocket 客户端：Python 侧与 Node（mineflayer）通信的唯一通道。

职责：
1. 建立 / 关闭与 Node WebSocket 服务端的连接；
2. 发送 tool_call / state_change 等消息；
3. 后台接收 tool_result / event：
   - tool_result 按 id 关联到对应工具调用请求并唤醒等待方；
   - event 推入事件队列，供 agent 主循环消费；
   - 收到 ping 自动回 pong（保活）。
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from websockets.asyncio.client import connect

from heybuddy.bridge import protocol

logger = logging.getLogger(__name__)

# 事件处理器：可同步可异步，入参为事件 payload
EventHandler = Callable[[dict[str, Any]], Awaitable[None] | None]


class BridgeClient:
    """与 Node 端通信的客户端，支持异步上下文管理器用法。"""

    def __init__(self, url: str, tool_timeout: float = 30.0) -> None:
        self.url = url
        self.tool_timeout = tool_timeout
        self._ws = None
        self._recv_task: asyncio.Task | None = None
        # 工具调用请求 id -> 等待结果的 Future
        self._pending: dict[str, asyncio.Future] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._event_handlers: list[EventHandler] = []

    async def __aenter__(self) -> "BridgeClient":
        await self.connect()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()

    async def connect(self) -> None:
        """建立连接并启动后台接收任务。"""
        self._ws = await connect(self.url)
        self._recv_task = asyncio.create_task(self._recv_loop())
        logger.info("已连接 WebSocket: %s", self.url)

    async def close(self) -> None:
        """关闭连接并清理未完成的请求。"""
        if self._recv_task:
            self._recv_task.cancel()
        if self._ws:
            try:
                await self._ws.close()
            except Exception:  # noqa: BLE001 连接可能已关闭
                pass
        for fut in self._pending.values():
            if not fut.done():
                fut.cancel()

    async def send(self, msg_type: str, payload: Any, msg_id: str | None = None) -> None:
        """发送一条消息。"""
        envelope = protocol.make_envelope(msg_type, payload, msg_id)
        await self._ws.send(protocol.encode(envelope))

    async def call_tool(self, name: str, args: dict[str, Any]) -> Any:
        """远程调用一个游戏工具：发送 tool_call 并等待对应 tool_result。

        这是「同步式」封装——内部仍是异步，但通过 Future + 超时等待，
        让上层工具函数可以直接 `await` 到结果，无需关心消息关联细节。
        """
        msg_id = uuid.uuid4().hex
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self._pending[msg_id] = fut
        try:
            await self.send(protocol.TYPE_TOOL_CALL, {"tool": name, "args": args}, msg_id)
            return await asyncio.wait_for(fut, timeout=self.tool_timeout)
        finally:
            self._pending.pop(msg_id, None)

    async def next_event(self) -> dict[str, Any]:
        """从事件队列取出一条游戏事件（无事件时阻塞等待）。"""
        return await self._event_queue.get()

    def on_event(self, handler: EventHandler) -> None:
        """注册一个事件处理器（在事件入队的同时被调用）。"""
        self._event_handlers.append(handler)

    async def _recv_loop(self) -> None:
        """后台接收循环：解析并分发每一条消息。"""
        async for raw in self._ws:
            try:
                envelope = protocol.decode(raw)
            except Exception:  # noqa: BLE001
                logger.exception("无法解析消息: %s", raw)
                continue
            await self._dispatch(envelope)

    async def _dispatch(self, envelope: dict) -> None:
        """按消息类型分发。"""
        msg_type = envelope.get("type")
        payload = envelope.get("payload") or {}

        if msg_type == protocol.TYPE_TOOL_RESULT:
            # 工具结果：唤醒等待中的 call_tool
            fut = self._pending.get(envelope.get("id"))
            if fut and not fut.done():
                if payload.get("ok"):
                    fut.set_result(payload.get("data"))
                else:
                    fut.set_exception(RuntimeError(payload.get("error") or "工具调用失败"))

        elif msg_type == protocol.TYPE_EVENT:
            # 游戏事件：入队 + 通知已注册的处理器
            await self._event_queue.put(payload)
            for handler in self._event_handlers:
                try:
                    result = handler(payload)
                    if asyncio.iscoroutine(result):
                        await result
                except Exception:  # noqa: BLE001
                    logger.exception("事件处理器异常")

        elif msg_type == protocol.TYPE_PING:
            await self.send(protocol.TYPE_PONG, {}, envelope.get("id"))

        # pong / 其他类型忽略

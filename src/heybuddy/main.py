"""入口：连接 Node WebSocket 服务端，构建 agent，循环处理游戏事件。

运行顺序（先在 Node 端 `node js/index.js`，再启动本入口）：
1. 加载配置、构建主/备模型；
2. 建立 WebSocket 连接（Python 是客户端，Node 是服务端）；
3. 组装远程工具 + agent + 中间件；
4. 向 Node 声明初始状态 WAITING（Node 据此低频采样）；
5. 循环消费游戏事件：收到聊天指令 -> 进入 ACTING -> 调 agent -> 回到 WAITING。
"""

from __future__ import annotations

import asyncio
import logging

from langchain_core.messages import HumanMessage

from heybuddy.agent.graph import build_agent
from heybuddy.agent.middleware import build_middleware
from heybuddy.agent.tools import build_tools
from heybuddy.bridge import protocol
from heybuddy.bridge.client import BridgeClient
from heybuddy.config import WS_URL, build_models

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger("heybuddy")


async def run() -> None:
    """主流程。"""
    primary, fallback = build_models()
    middleware = build_middleware(primary, fallback)

    async with BridgeClient(WS_URL) as bridge:
        tools = build_tools(bridge)
        agent = build_agent(primary, tools, tuple(middleware))

        # 初始为 WAITING，通知 Node 降低采样频率以节省 token
        await bridge.send(protocol.TYPE_STATE_CHANGE, {"state": protocol.STATE_WAITING})

        logger.info("HeyBuddy agent 已就绪，等待游戏事件...")
        while True:
            event = await bridge.next_event()
            await handle_event(bridge, agent, event)


async def handle_event(bridge: BridgeClient, agent, event: dict) -> None:
    """处理一条游戏事件。当前只处理聊天指令（kind == 'command'）。"""
    kind = event.get("kind")
    if kind != "command":
        return  # 世界摘要等其他事件暂不触发决策

    data = event.get("data") or {}
    command = data.get("command")
    if not command:
        return

    logger.info(
        "收到指令 [%s] @%s: %s (%s)",
        data.get("username"),
        data.get("agentName"),
        command,
        data.get("taskType"),
    )

    # 进入 ACTING，通知 Node 提高采样频率
    await bridge.send(protocol.TYPE_STATE_CHANGE, {"state": protocol.STATE_ACTING})

    try:
        # 把玩家指令作为一条用户消息喂给 agent，触发「决策 -> 工具调用」循环
        result = await agent.ainvoke({"messages": [HumanMessage(content=command)]})
        last = result.get("messages", [None])[-1] if result.get("messages") else None
        # agent 的最终回复仅用于日志；真正对玩家可见的是 agent 调用 chat 工具发出的内容
        if last is not None:
            logger.info("agent 回复: %s", getattr(last, "content", ""))
    except Exception:  # noqa: BLE001 单条指令失败不应拖垮常驻进程
        logger.exception("处理指令失败")
    finally:
        # 无论成败都回到 WAITING，恢复低频采样
        await bridge.send(protocol.TYPE_STATE_CHANGE, {"state": protocol.STATE_WAITING})


def main() -> None:
    """脚本入口。"""
    asyncio.run(run())

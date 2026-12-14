"""把 Node 端（mineflayer）的游戏操作封装成 LangChain 工具。

这里的每个工具都只是「远程代理」：把参数通过 WebSocket 发给 Node，
由 Node 真正执行并回传结果。LLM 只看到「工具名 + 描述 + 参数 schema」，
完全感知不到跨语言通信的存在。

新增一个游戏工具的步骤：
1. 在 js/tools/index.js 的 tools map 里加实现；
2. 在本文件 build_tools 里加一个对应的 @tool 包装。
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from heybuddy.bridge.client import BridgeClient


def build_tools(bridge: BridgeClient) -> list:
    """基于一个 BridgeClient 实例构造工具列表（闭包捕获 bridge）。"""

    @tool
    async def chat(message: str) -> str:
        """在游戏聊天框发送一条消息（向玩家汇报进度或结果的主要方式）。

        Args:
            message: 要发送到游戏聊天框的文本内容。
        """
        result = await bridge.call_tool("chat", {"message": message})
        return str(result)

    @tool
    async def get_position() -> str:
        """获取机器人当前坐标 (x, y, z)。"""
        result = await bridge.call_tool("get_position", {})
        return str(result)

    @tool
    async def get_health() -> str:
        """获取机器人当前血量与饥饿值。"""
        result = await bridge.call_tool("get_health", {})
        return str(result)

    @tool
    async def get_nearby_entities(radius: int = 16) -> str:
        """获取机器人周围一定半径内的实体（怪物/玩家/动物等）。

        Args:
            radius: 搜索半径（格），默认 16。
        """
        result = await bridge.call_tool("get_nearby_entities", {"radius": radius})
        return str(result)

    @tool
    async def look_at(x: float, y: float, z: float) -> str:
        """让机器人转向并看向某个坐标点。

        Args:
            x: 目标点 X 坐标。
            y: 目标点 Y 坐标。
            z: 目标点 Z 坐标。
        """
        result = await bridge.call_tool("look_at", {"x": x, "y": y, "z": z})
        return str(result)

    return [chat, get_position, get_health, get_nearby_entities, look_at]

"""HeyBuddy —— 《我的世界》 AI 游戏伙伴。

Python 端：LangGraph agent（大脑）
Node 端：mineflayer 机器人（手脚）
两者通过 WebSocket 通信。
"""

from heybuddy.main import main

__all__ = ["main"]

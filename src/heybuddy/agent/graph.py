"""组装 LangGraph Agent（基于 langchain.agents.create_agent）。

create_agent 已内置「模型调用工具直到停止」的循环，契合 ACTING 阶段：
LLM 根据玩家指令决定调用哪些游戏工具，工具再通过 bridge 远程执行。

WAITING / ACTING / FREE 三态的状态机、LongTask 条件触发、FREE 自主探索
等更复杂的编排，属于后续增量（自定义 StateGraph），当前先把
「聊天指令 → 决策 → 工具调用 → 回传」这条闭环跑通。
"""

from __future__ import annotations

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel

# 系统提示词：定义 agent 的人设与行为约束
SYSTEM_PROMPT = (
    "你是《我的世界》里的 AI 游戏伙伴 HeyBuddy。"
    "玩家会通过聊天框向你下达指令，你需要调用可用的游戏工具完成目标。"
    "执行过程中与完成后，都要用 chat 工具向玩家简洁地汇报（中文）。"
    "不要输出多余的、玩家看不到的文字。"
)


def build_agent(model: BaseChatModel, tools: list, middleware: tuple = ()):
    """创建 agent 图。

    Args:
        model: 主 ChatModel 实例。
        tools: 远程游戏工具列表（见 tools.build_tools）。
        middleware: 中间件列表（上下文压缩、备用模型等）。

    Returns:
        CompiledStateGraph，调用方式：await agent.ainvoke({"messages": [...]})
    """
    return create_agent(
        model=model,
        tools=tools,
        middleware=middleware,
        system_prompt=SYSTEM_PROMPT,
        name="HeyBuddy",
    )

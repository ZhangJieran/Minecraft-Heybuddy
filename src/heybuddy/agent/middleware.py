"""Agent 中间件：上下文压缩 + 备用模型。

修复原实现的三处问题：
1. 原代码 `from langchain import init_chat_model` 导入路径在 langchain 1.6 下不存在；
2. 原代码 `trigger=[(fraction, 0.8)]` 使用了未定义的 `fraction` 变量，
   正确写法是字符串字面量 `("fraction", 0.8)`；此处改用绝对 token 数，
   避免部分自定义 provider 缺少模型 profile 时无法使用分数阈值；
3. 原代码把类名 `SummarizationMiddleware` / `ModelFallbackMiddleware`
   直接覆盖成实例变量名，易混淆，这里改为小写实例名。
"""

from __future__ import annotations

from langchain.agents.middleware import ModelFallbackMiddleware, SummarizationMiddleware
from langchain_core.language_models import BaseChatModel


def build_middleware(
    model: BaseChatModel,
    fallback_model: BaseChatModel | None = None,
) -> list:
    """构建 agent 中间件列表。

    Args:
        model: 主模型（上下文压缩用同一模型生成摘要）。
        fallback_model: 备用模型；为 None 时不启用降级。

    Returns:
        中间件实例列表，直接传给 create_agent 的 middleware 参数。
    """
    middleware = [
        # 上下文压缩：累计达到 6000 token 时触发摘要，保留最近 20 条消息
        SummarizationMiddleware(
            model=model,
            trigger=[("tokens", 6000)],
            keep=("messages", 20),
        ),
    ]

    if fallback_model is not None:
        # 备用模型：主模型调用失败时依次降级
        middleware.append(ModelFallbackMiddleware(fallback_model))

    return middleware

"""集中读取环境变量并构建模型实例。

启动时先用 `load_dotenv` 加载项目根目录的 `.env`，
再通过 `os.getenv` 读取，并构建主 / 备 ChatModel 实例。

修复原 main.py / createAgent.py 的两个问题：
- `init_chat_model` 的正确导入路径是 `langchain.chat_models`（原代码
  `from langchain import init_chat_model` 在 langchain 1.6 下不存在）；
- `max_tokens` 原先写死为 1000000（超出大多数模型上限），改为可配置。
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# 必须在读取任何环境变量之前加载 .env；用 __file__ 定位到项目根目录
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# 主模型（默认走 OpenAI 兼容协议，base_url 指向智谱 GLM）
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "openai")
MODEL = os.getenv("MODEL", "glm-4.7-flash")
BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")

# 备用模型（主模型报错时兜底，见 middleware.py 的 ModelFallbackMiddleware）
FALLBACK_MODEL_PROVIDER = os.getenv("FALLBACK_MODEL_PROVIDER", "openai")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL")
FALLBACK_BASE_URL = os.getenv("FALLBACK_BASE_URL")
FALLBACK_API_KEY = os.getenv("FALLBACK_API_KEY")

# 模型通用参数
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "5"))

# 与 Node 端 WebSocket 服务端的连接地址
WS_URL = os.getenv("WS_URL", "ws://127.0.0.1:8765")


def build_models():
    """构建主模型与备用模型；备用模型未配置时返回 None。"""
    primary = init_chat_model(
        model=MODEL,
        model_provider=MODEL_PROVIDER,
        base_url=BASE_URL,
        api_key=API_KEY,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        max_retries=MAX_RETRIES,
    )
    if not FALLBACK_MODEL:
        return primary, None
    fallback = init_chat_model(
        model=FALLBACK_MODEL,
        model_provider=FALLBACK_MODEL_PROVIDER,
        base_url=FALLBACK_BASE_URL,
        api_key=FALLBACK_API_KEY,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        max_retries=MAX_RETRIES,
    )
    return primary, fallback

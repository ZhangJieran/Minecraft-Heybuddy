# HeyBuddy 项目 Handoff 文档

> 本文档用于交接：总结已完成的工作、代码怎么组织、目录与代码结构，以及后续怎么继续开发。
> 生成日期：2026-12-14

---

## 1. 项目简介

《我的世界》AI 游戏伙伴。通过 mineflayer 把 agent 接入 Minecraft，读取游戏数据并执行游戏操作。

- **Python 端**：LangGraph（langchain 1.6）实现 agent「大脑」
- **Node 端**：mineflayer 实现机器人「手脚」
- **通信**：WebSocket（Node 为服务端、Python 为客户端）

核心闭环：玩家聊天框发 `@Bob:指令` → mineflayer 收到并解析 → WebSocket 推给 Python → LLM 决策 → 调游戏工具 → 结果回传。

---

## 2. 已完成工作总览

| 模块 | 内容 | 状态 |
|---|---|---|
| Node 端 `js/` | 机器人、聊天解析、事件节流、工具执行器、WS 服务端、入口 | ✅ 完成 |
| Python 端 `src/heybuddy/` | 配置、协议、WS 客户端、远程工具、agent 装配、事件循环 | ✅ 完成 |
| 通信 | WebSocket 双向通信、工具调用请求-响应关联、状态节流 | ✅ 完成 |
| 依赖 | `ws`、`langchain-openai`、`langchain-deepseek`、`websockets` | ✅ 已装 |
| 既有代码修正 | 见 §6 | ✅ 完成 |

**验证结果**（均已通过）：
- 全部 JS `node --check`、Python `py_compile` 通过；
- `import heybuddy`、模型构建、agent 装配（5 工具 + 2 中间件 → CompiledStateGraph）集成测试通过；
- `load_dotenv` 自动加载 `.env` 验证通过。

---

## 3. 目录结构

```text
HeyBuddy/
├── Agent.md                      # 需求文档（状态机/聊天协议/任务分类）
├── README.md                     # 空，待补
├── pyproject.toml                # Python 包 heybuddy + 依赖 + 入口脚本
├── package.json                  # Node 依赖 + "type":"module" + start 脚本
├── docker-compose.yaml           # MC 服务端（Paper 26.1.2 离线服）
├── docker/
│   └── Dockerfile.minecraft-server
├── data/                         # 服务端存档/配置（gitignore）
├── docs/
│   ├── 项目实现规划.md            # 架构与路线
│   ├── 代码审查导读.md            # 审查用阅读顺序
│   └── handoff.md                # 本文档
├── .env                          # 环境变量（含密钥，gitignore）
├── .env.example                  # 环境变量模板
├── .gitignore
│
├── src/                          # ── Python 端 ──
│   └── heybuddy/
│       ├── __init__.py           # 导出 main()
│       ├── main.py               # 入口：事件循环
│       ├── config.py             # load_dotenv + 读配置 + 建模型
│       ├── agent/
│       │   ├── __init__.py
│       │   ├── graph.py          # create_agent 装配 + 系统提示词
│       │   ├── middleware.py     # 上下文压缩 + 备用模型
│       │   └── tools.py          # 远程工具（LLM 可见）
│       └── bridge/
│           ├── __init__.py
│           ├── protocol.py       # 消息信封/类型/状态常量
│           └── client.py         # WebSocket 客户端 + 请求-响应关联
│
└── js/                           # ── Node 端 ──
    ├── index.js                  # 入口：装配 bot/bridge/sensor
    ├── bot/
    │   └── bot.js                # mineflayer 机器人实例
    ├── chat/
    │   └── parser.js             # 聊天指令解析（纯函数）
    ├── sensors/
    │   └── throttle.js           # 按状态节流推送世界摘要
    ├── tools/
    │   └── index.js              # 游戏工具执行器
    └── bridge/
        └── server.js             # WebSocket 服务端
```

---

## 4. 代码结构（模块职责与依赖）

### 4.1 Node 端（依赖方向：index → 各模块）

| 文件 | 职责 | 关键点 |
|---|---|---|
| `js/index.js` | 入口装配 | 读 env → 建 bot/bridge/sensor → 绑定 chat；`let sensor` 先声明后赋值解 bridge↔sensor 循环引用 |
| `js/bot/bot.js` | 机器人生命周期 | `createBot()`，打印 spawn/error/kicked/end |
| `js/chat/parser.js` | 指令解析 | 纯函数 `parseCommand(msg)`；正则 `^@([^:\s]+):(.+)$` + 后缀 `%(LongTask\|LT\|TempTask\|TT)` |
| `js/sensors/throttle.js` | 事件节流 | `SensorHub`；WAITING 低频 5s、ACTING/FREE 高频 1s 推 `world_summary` |
| `js/tools/index.js` | 工具执行 | `tools` map（chat/get_position/get_health/get_nearby_entities/look_at）；`runTool(bot,name,args)` |
| `js/bridge/server.js` | WS 服务端 | `BridgeServer`；收 tool_call/state_change/ping，回 tool_result/event/pong；单连接 |

### 4.2 Python 端（依赖方向：main → config/bridge/agent）

| 文件 | 职责 | 关键点 |
|---|---|---|
| `src/heybuddy/main.py` | 入口事件循环 | `run()` 建模型→连 bridge→建 agent→声明 WAITING→`next_event()` 循环；`handle_event` 只在 `kind=='command'` 决策，WAITING↔ACTING |
| `src/heybuddy/config.py` | 配置+建模 | `load_dotenv(Path(__file__).resolve().parents[2]/".env")`；模块级常量 `os.getenv`；`build_models()` 直接两次 `init_chat_model` |
| `src/heybuddy/bridge/protocol.py` | 通信契约 | 消息类型常量 + 状态常量 + `make_envelope/encode/decode` |
| `src/heybuddy/bridge/client.py` | WS 客户端 | `BridgeClient`；`call_tool` 用 `uuid+Future+wait_for` 关联请求；`_recv_loop` 后台分发 |
| `src/heybuddy/agent/tools.py` | 远程工具 | `build_tools(bridge)` 返回 5 个 `@tool` 异步函数，各自 `await bridge.call_tool(...)` |
| `src/heybuddy/agent/graph.py` | agent 装配 | `create_agent(model,tools,middleware,system_prompt,name)` |
| `src/heybuddy/agent/middleware.py` | 中间件 | `SummarizationMiddleware(trigger=[("tokens",6000)], keep=("messages",20))` + `ModelFallbackMiddleware(fallback)` |

---

## 5. 核心数据流（一次玩家指令）

```text
玩家输入 @Bob:你好
  │
  ▼
[Node] bot.on('chat') → parseCommand → {agentName:'Bob', command:'你好', taskType:'TempTask'}
  │  (agentName 匹配 Bob 或 all → sensor.setState('ACTING') → bridge.send('event', {kind:'command',...}))
  ▼
[WS]  event 消息
  ▼
[Python] BridgeClient._recv_loop → _dispatch → 入 _event_queue
  ▼
[Python] main.handle_event(kind=='command') → state_change=ACTING → agent.ainvoke([HumanMessage(command)])
  ▼
[LangGraph] LLM 决策 → 调工具（如 chat）→ tools.py → bridge.call_tool('chat',{...})
  ▼
[WS]  tool_call 消息
  ▼
[Node] server._handleMessage('tool_call') → runTool('chat') → bot.chat(...) → 回 tool_result
  ▼
[Python] _dispatch 按 id 唤醒 call_tool 的 Future → 工具结果喂回 LLM
  ▼
[Python] agent 完成 → finally state_change=WAITING
```

---

## 6. 关键技术决策与修正

**通信选型**：WebSocket（Node 服务端 / Python 客户端），双向实时，契合常驻事件驱动。

**状态机**：WAITING/ACTING/FREE 三态暂以「状态字段」体现（`state_change` 消息控制节流），完整 FSM 留待后续；当前只实现 WAITING↔ACTING。

**本次修正的既有错误**：
1. `init_chat_model` 导入路径：`from langchain import` → `from langchain.chat_models import`；
2. `middleware.py`：未定义 `fraction` 变量、类名被实例覆盖、导入路径错误；
3. `max_tokens`：原写死 1000000 → 改可配置，`.env` 里也把 `MAX_TOKENS` 从 1000000 改成 4096（GLM-4.7-flash 上限 393216）；
4. `package.json` 补 `"type":"module"` 与 `ws`；
5. 删除冗余的 `createAgent.py`（逻辑并入 config/graph）；
6. `.gitignore` 补 `.env` 与 `node_modules/`。

**省 token 节流**：Node 按状态变频推送世界摘要，聊天指令永远实时。

---

## 7. 跨语言通信契约（改动须两端同步）

| 契约 | Node 侧 | Python 侧 |
|---|---|---|
| 消息类型 | `server.js` 的 `type` 分支 | `protocol.py` `TYPE_*` |
| 工具名 | `tools/index.js` 的 key | `agent/tools.py` `call_tool("...")` |
| 事件 kind | `index.js`(`command`) / `throttle.js`(`world_summary`) | `main.py` 判断 `kind=='command'` |
| 状态字符串 | `throttle.js` `VALID_STATES` | `protocol.py` `STATE_*` |
| tool_result | `{ok, data\|error}` | `client.py` 按 `ok` 分支 |

信封格式：`{ type, id, timestamp, payload }`。

---

## 8. 如何启动

```powershell
# 1. MC 服务端
docker compose up -d
docker compose logs -f mc        # 看到 "Done" 即就绪

# 2. Node 端（机器人 + WS 服务端，端口 8765）
node js/index.js

# 3. Python 端（自动加载 .env）
.venv\Scripts\heybuddy
```

进游戏：客户端连 `127.0.0.1:25565`（离线服），聊天输入 `@Bob:你好` 等指令。

---

## 9. 配置说明（`.env`）

| 变量 | 说明 |
|---|---|
| `MODEL_PROVIDER` / `MODEL` / `BASE_URL` / `API_KEY` | 主模型（当前 GLM-4.7-flash，OpenAI 兼容） |
| `FALLBACK_*` | 备用模型（deepseek-flash） |
| `TEMPERATURE` / `MAX_TOKENS` / `MAX_RETRIES` | 模型通用参数 |
| `WS_URL` | Python 连接 Node 的地址 |

Node 侧环境变量（默认值）：`BOT_USERNAME=Bob`、`MC_HOST=127.0.0.1`、`MC_PORT=25565`、`MC_VERSION=26.1`、`WS_PORT=8765`。

---

## 10. 已知问题与待办

- 移动/寻路未实现（需 `mineflayer-pathfinder`），当前只有 `look_at`；
- 工具集偏少：无挖掘、放置、开箱等；
- 状态机仅 WAITING↔ACTING，`FREE`、LongTask 条件触发、FREE 自主探索未实现；
- 多 agent（`@All` 路由）结构已预留（`agentName` 判断），实际只有单 bot；
- `BridgeServer` 当前仅支持单个 Python 连接；
- `world_summary` 事件尚未接入决策（`main.py` 只消费 `command`）；
- Node/Python 两个 agent 进程尚未 docker 化，`README.md` 为空。

---

## 11. 下一步建议

1. **补移动/寻路**：接入 `mineflayer-pathfinder`，加 `move_to` / `dig` / `place` 等工具（Node 加实现 + Python 加 `@tool` 包装）；
2. **补全状态机**：WAITING/ACTING/FREE + LongTask 条件触发 + FREE 自主探索（自定义 StateGraph）；
3. **接入 `world_summary` 决策**：让 WAITING 状态下的摘要事件触发 LongTask/FREE 判断；
4. **多 agent**：按 `agentName` 路由，支持多个 bot；
5. **docker 化 agent 进程**：把 Node/Python 也加入 docker-compose，环境变量由 compose 注入；
6. **补 `README.md`**：项目说明、启动步骤、架构图。

---

> 阅读入口建议：先 `bridge/protocol.py`（契约）→ `js/index.js`（Node 装配）→ `main.py`（事件循环），详见 `docs/代码审查导读.md`。

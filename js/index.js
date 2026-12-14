// Node 端入口。
//
// 启动流程：
//   1. 创建 mineflayer 机器人；
//   2. 启动 WebSocket 服务端，等待 Python agent 连接；
//   3. 绑定聊天指令（实时转发，不受节流）；
//   4. 上线后启动事件传感器（按 agent 状态节流推送世界摘要）。

import { createBot } from './bot/bot.js'
import { parseCommand } from './chat/parser.js'
import { runTool } from './tools/index.js'
import { BridgeServer } from './bridge/server.js'
import { SensorHub } from './sensors/throttle.js'

// ---- 从环境变量读取配置，便于 docker 化 ----
const BOT_USERNAME = process.env.BOT_USERNAME || 'Bob' // 机器人名即 agent 名
const MC_HOST = process.env.MC_HOST || '127.0.0.1'
const MC_PORT = Number(process.env.MC_PORT || 25565)
const MC_VERSION = process.env.MC_VERSION || '26.1' // 与服务端 Paper 26.1 协议匹配
const WS_PORT = Number(process.env.WS_PORT || 8765)

// 创建机器人
const bot = createBot({
  host: MC_HOST,
  port: MC_PORT,
  username: BOT_USERNAME,
  version: MC_VERSION,
})

// 先声明 sensor，再在 bridge 的回调里懒引用，解决二者的循环依赖
let sensor

// 桥接服务端：接收 Python 的工具调用 / 状态声明
const bridge = new BridgeServer({
  port: WS_PORT,
  runTool: (name, args) => runTool(bot, name, args),
  onStateChange: (state) => sensor && sensor.setState(state),
})

// 事件传感器：按状态节流地向 Python 推送世界摘要
sensor = new SensorHub({
  bot,
  sendEvent: (payload) => bridge.send('event', payload),
})

// 聊天指令：解析并实时转发（这是玩家指令的唯一入口，永不节流）
bot.on('chat', (username, message) => {
  const parsed = parseCommand(message)
  if (!parsed) return // 不含 @ 或格式非法，忽略

  // 只有发给自己（或 @All）的指令才处理
  const target = parsed.agentName.toLowerCase()
  if (target !== BOT_USERNAME.toLowerCase() && target !== 'all') return

  // 收到指令，立即进入 ACTING，提高采样频率
  sensor.setState('ACTING')
  bridge.send('event', { kind: 'command', data: { username, ...parsed } })
})

// 上线后再开始周期推送（此时 bot.entity 才可用）
bot.once('spawn', () => sensor.start())

// 启动桥接服务端
bridge.start()

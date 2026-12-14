// WebSocket 服务端（桥接层）。
//
// 架构：Node 是服务端，Python agent 是客户端（见 docs/项目实现规划.md）。
// 本模块负责消息的「收发与分发」，不包含任何游戏逻辑：
//   - 收到 tool_call   -> 交给 runTool 执行，回传 tool_result；
//   - 收到 state_change-> 交给 onStateChange 调整采样频率；
//   - 收到 ping        -> 回 pong（保活）；
//   - 对外提供 send()  -> 主动向 Python 推送 event / tool_result。

import { WebSocketServer } from 'ws'
import { randomUUID } from 'node:crypto'

export class BridgeServer {
  /**
   * @param {object} opts
   * @param {number} opts.port 监听端口
   * @param {(name: string, args: object) => Promise<object>} opts.runTool 工具执行回调
   * @param {(state: string) => void} [opts.onStateChange] agent 状态变化回调
   */
  constructor({ port, runTool, onStateChange }) {
    this.port = port
    this.runTool = runTool
    this.onStateChange = onStateChange
    this.wss = null
    this.socket = null // 当前仅支持单个 Python agent 连接
  }

  /** 启动 WebSocket 服务端。 */
  start() {
    this.wss = new WebSocketServer({ port: this.port })

    this.wss.on('connection', (socket) => {
      this.socket = socket
      console.log('[bridge] Python agent 已连接')

      socket.on('message', (data) => this._handleMessage(socket, data))
      socket.on('close', () => {
        this.socket = null
        console.log('[bridge] Python agent 已断开')
      })
      socket.on('error', (err) => console.error('[bridge] 连接错误:', err))
    })

    console.log(`[bridge] WebSocket 服务端已启动: ws://127.0.0.1:${this.port}`)
  }

  /** 向 Python 推送一条消息（无连接时静默忽略）。 */
  send(type, payload, id) {
    if (!this.socket || this.socket.readyState !== this.socket.OPEN) return
    this.socket.send(
      JSON.stringify({
        type,
        id: id || randomUUID(),
        timestamp: Date.now(),
        payload,
      }),
    )
  }

  /** 处理来自 Python 的一条消息。 */
  async _handleMessage(socket, raw) {
    let msg
    try {
      msg = JSON.parse(raw.toString())
    } catch {
      return // 无法解析的消息直接丢弃
    }

    const { type, id, payload = {} } = msg

    switch (type) {
      case 'tool_call': {
        // 执行工具，成功/失败都回传 tool_result，并携带原 id 以便 Python 关联请求
        try {
          const data = await this.runTool(payload.tool, payload.args)
          this.send('tool_result', { ok: true, data }, id)
        } catch (err) {
          this.send('tool_result', { ok: false, error: String((err && err.message) || err) }, id)
        }
        break
      }
      case 'state_change':
        if (this.onStateChange) this.onStateChange(payload.state)
        break
      case 'ping':
        this.send('pong', {}, id)
        break
      default:
        break
    }
  }
}

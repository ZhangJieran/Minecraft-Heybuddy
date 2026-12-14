// 事件采集与节流。
//
// 目标（来自 Agent.md 第 3 节）：agent 处于 WAITING 时，不应高频地把游戏数据
// 塞给 Python，否则 agent 会为大概率「无需行动」的数据反复判断，白白浪费 token。
//
// 因此这里根据 agent 状态调整「世界摘要」的推送频率：
//   WAITING —— 低频（默认 5s 一次）
//   ACTING/FREE —— 高频（默认 1s 一次）
// 聊天指令永远实时转发（在 index.js 里单独处理，不经本模块节流）。

const VALID_STATES = ['WAITING', 'ACTING', 'FREE']

export class SensorHub {
  /**
   * @param {object} opts
   * @param {import('mineflayer').Bot} opts.bot mineflayer 机器人实例
   * @param {(payload: object) => void} opts.sendEvent 把事件 payload 交给桥接层推送
   * @param {number} [opts.lowFreqMs] WAITING 时的推送间隔（毫秒）
   * @param {number} [opts.highFreqMs] ACTING/FREE 时的推送间隔（毫秒）
   */
  constructor({ bot, sendEvent, lowFreqMs = 5000, highFreqMs = 1000 }) {
    this.bot = bot
    this.sendEvent = sendEvent
    this.lowFreqMs = lowFreqMs
    this.highFreqMs = highFreqMs
    this.state = 'WAITING'
    this._timer = null
  }

  /** 更新采样状态，状态变化时重启定时器以切换频率。 */
  setState(state) {
    if (!VALID_STATES.includes(state)) return
    if (this.state === state) return
    this.state = state
    console.log(`[sensor] 采样状态 -> ${state}`)
    this._restart()
  }

  /** 上线后开始周期推送世界摘要。 */
  start() {
    this._restart()
  }

  /** 依据当前状态重建定时器，实现不同的推送频率。 */
  _restart() {
    if (this._timer) clearInterval(this._timer)
    const interval = this.state === 'WAITING' ? this.lowFreqMs : this.highFreqMs
    this._timer = setInterval(() => this._pushSummary(), interval)
  }

  /** 组装一份轻量「世界摘要」推给 Python，作为 agent 的观察输入。 */
  _pushSummary() {
    if (!this.bot.entity) return // 尚未真正进入世界，无数据可读

    const pos = this.bot.entity.position
    const nearby = Object.values(this.bot.entities)
      .filter((e) => e !== this.bot.entity && e.position)
      .filter((e) => e.position.distanceTo(pos) <= 16)
      .slice(0, 20)
      .map((e) => ({ name: e.username || e.name, type: e.type }))

    this.sendEvent({
      kind: 'world_summary',
      data: {
        position: { x: pos.x, y: pos.y, z: pos.z },
        health: this.bot.health,
        food: this.bot.food,
        nearby,
      },
    })
  }
}

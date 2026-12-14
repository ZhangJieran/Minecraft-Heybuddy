// 创建并管理 mineflayer 机器人实例。
//
// 职责单一：只负责「建连接 + 打印生命周期日志」，
// 具体的聊天解析 / 事件节流 / 工具执行都各自独立成模块，便于复用与测试。

import mineflayer from 'mineflayer'

/**
 * 创建并返回一个 mineflayer 机器人实例。
 * @param {object} options mineflayer.createBot 的配置项（host/port/username/version 等）
 * @returns {import('mineflayer').Bot}
 */
export function createBot(options) {
  const bot = mineflayer.createBot(options)

  // 上线后只触发一次：此时 bot.entity 才可用，是开始采集数据的安全时机
  bot.once('spawn', () => {
    console.log(`[bot] ${bot.username} 已上线`)
  })

  // 运行期错误：打印但不断开，避免偶发异常直接杀掉进程
  bot.on('error', (err) => console.error('[bot] error:', err))

  // 被服务器踢出 / 主动断开：仅记录原因
  bot.on('kicked', (reason) => console.log('[bot] 被踢出:', reason))
  bot.on('end', (reason) => console.log('[bot] 断开连接:', reason))

  return bot
}

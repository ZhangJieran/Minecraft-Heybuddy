// 游戏工具执行器。
//
// 这里是 Node 端「真正动手」的地方：把 Python agent 发来的
// { tool, args } 翻译成 mineflayer 调用，并把结果序列化成 JSON 返回。
//
// 约定：每个工具函数形如 (bot, args) => 结果（结果必须是可 JSON 序列化的对象）。
// 新增工具只需在此 map 里加一个函数，并在 Python 端 tools.py 里补一个对应的包装。

const tools = {
  // 在游戏聊天框发送一条消息（agent 向玩家汇报的主要手段）
  chat: (bot, { message }) => {
    bot.chat(String(message))
    return { sent: true, message: String(message) }
  },

  // 获取机器人当前坐标（保留两位小数，便于阅读）
  get_position: (bot) => {
    const p = bot.entity.position
    const round = (n) => Math.round(n * 100) / 100
    return { x: round(p.x), y: round(p.y), z: round(p.z) }
  },

  // 获取机器人当前血量与饥饿值
  get_health: (bot) => ({ health: bot.health, food: bot.food }),

  // 获取周围一定半径内的实体（怪物/玩家/动物等），最多返回 50 条
  get_nearby_entities: (bot, { radius = 16 } = {}) => {
    const me = bot.entity.position
    return Object.values(bot.entities)
      .filter((e) => e !== bot.entity && e.position)
      .filter((e) => e.position.distanceTo(me) <= radius)
      .slice(0, 50)
      .map((e) => ({
        name: e.username || e.name,
        type: e.type,
        distance: Math.round(e.position.distanceTo(me)),
      }))
  },

  // 让机器人转向并看向某个坐标（移动/寻路留待后续接入 pathfinder）
  look_at: (bot, { x, y, z }) => {
    bot.lookAt({ x, y, z })
    return { lookedAt: { x, y, z } }
  },
}

/**
 * 执行一个远程工具调用。
 * @param {import('mineflayer').Bot} bot
 * @param {string} name 工具名
 * @param {object} [args] 工具参数
 * @returns {Promise<object>} 工具执行结果
 */
export async function runTool(bot, name, args = {}) {
  const fn = tools[name]
  if (typeof fn !== 'function') {
    throw new Error(`未知工具: ${name}`)
  }
  return await fn(bot, args)
}

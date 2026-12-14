// 聊天指令解析器。
//
// 规则（来自 Agent.md）：
//   1. 只有以 `@` 开头的消息才会被接收；
//   2. 格式为 `@<agentName>:<command>`，例如 `@Bob:帮我砍点木头`；
//   3. `<agentName>` 为 `All` 时表示所有 agent 都执行；
//   4. 末尾可选任务后缀 `%LongTask` / `%LT`（长期任务），
//      `%TempTask` / `%TT`（短期任务）；不带后缀默认是 TempTask；
//   5. 只有 `@` 而没有 agentName，或格式非法，返回 null。

// 任务类型后缀正则：`%LongTask` / `%LT` / `%TempTask` / `%TT`（忽略大小写，允许末尾空白）
const TASK_SUFFIX = /%(LongTask|LT|TempTask|TT)\s*$/i

/**
 * 解析一条聊天消息为结构化指令。
 * @param {string} rawMessage 玩家在聊天框输入的内容
 * @returns {{ agentName: string, command: string, taskType: 'LongTask' | 'TempTask' } | null}
 */
export function parseCommand(rawMessage) {
  // 去掉聊天消息里可能混入的颜色代码（§x），并去除首尾空白
  const message = String(rawMessage).replace(/§./g, '').trim()

  // 必须严格匹配：`@` 后紧跟 agent 名，再用 `:` 分隔指令内容
  //   [^:\s]+  —— agentName 不能包含冒号或空白
  //   (.+)     —— 指令内容至少一个字符
  const match = /^@([^:\s]+):(.+)$/.exec(message)
  if (!match) return null

  const agentName = match[1]
  let command = match[2].trim()

  // 默认按短期任务处理
  let taskType = 'TempTask'

  // 识别并剥离任务类型后缀
  const suffix = TASK_SUFFIX.exec(command)
  if (suffix) {
    const tag = suffix[1].toLowerCase()
    taskType = tag === 'longtask' || tag === 'lt' ? 'LongTask' : 'TempTask'
    command = command.slice(0, suffix.index).trim()
  }

  // 去掉后缀后若指令为空，视为非法
  if (!command) return null

  return { agentName, command, taskType }
}

# Mineflayer `bot.on()` 全部事件速查表

> 数据来源：`mineflayer@4.39.1` 的 `index.d.ts`（`BotEvents` 接口）
> 用法：`bot.on('事件名', (参数...) => { ... })`

---

## 目录

- [Mineflayer `bot.on()` 全部事件速查表](#mineflayer-boton-全部事件速查表)
  - [目录](#目录)
  - [连接与生命周期](#连接与生命周期)
  - [聊天与消息](#聊天与消息)
  - [角色状态](#角色状态)
  - [实体（Entity）](#实体entity)
  - [玩家（Player）](#玩家player)
  - [方块与世界](#方块与世界)
  - [声音](#声音)
  - [移动与物理](#移动与物理)
  - [窗口与物品栏](#窗口与物品栏)
  - [睡眠](#睡眠)
  - [计分板（Scoreboard）](#计分板scoreboard)
  - [队伍（Team）](#队伍team)
  - [Boss 血条](#boss-血条)
  - [其他](#其他)
  - [补充：常用事件速记](#补充常用事件速记)

---

## 连接与生命周期

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `login` | 登录服务器成功（`spawn` 之前） | 无 |
| `spawn` | 机器人出现在世界中 | 无 |
| `respawn` | 重生时 | 无 |
| `spawnReset` | 生成点重置时 | 无 |
| `game` | 游戏状态改变时 | 无 |
| `kicked` | 被服务器踢出时 | `reason: string`（原因）、`loggedIn: boolean` |
| `end` | 连接结束时（服务器关闭/被踢/主动退出） | `reason: string` |
| `error` | 发生错误时 | `err: Error` |

> 核心事件示例：
>
> ```js
> bot.once('spawn', () => console.log('上线了'))
> bot.on('error', (err) => console.error(err))
> bot.on('end', (reason) => console.log('断开:', reason))
> ```

---

## 聊天与消息

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `chat` | 玩家在聊天栏发言 | `username, message, translate, jsonMsg, matches` |
| `whisper` | 收到私聊（/tell） | `username, message, translate, jsonMsg, matches` |
| `message` | 收到任意聊天消息（含系统消息） | `jsonMsg: ChatMessage, position: string` |
| `messagestr` | 收到任意聊天消息（纯字符串形式） | `message: string, position: string, jsonMsg` |
| `unmatchedMessage` | 收到未被任何 chat pattern 匹配的消息 | `stringMsg: string, jsonMsg` |
| `actionBar` | 动作栏消息（物品栏上方的文字） | `jsonMsg: ChatMessage` |
| `title` | 屏幕标题/副标题 | `text: string, type: 'subtitle' \| 'title'` |

> 聊天事件参数说明：
>
> - `username`：发言玩家名
> - `message`：纯文本消息
> - `translate`：翻译键（可能为 `null`）
> - `jsonMsg`：结构化消息对象
> - `matches`：`bot.chatAddPattern()` 注册的正则匹配结果（可能为 `null`）

---

## 角色状态

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `health` | 血量变化 | 无 |
| `breath` | 氧气值变化（潜水时） | 无 |
| `death` | 机器人死亡时 | 无 |
| `rain` | 天气开始下雨/停止 | 无 |
| `time` | 游戏时间更新 | 无 |
| `experience` | 经验值变化 | 无 |
| `abilities` | 能力变化（如飞行权限） | `abilities: Abilities` |

---

## 实体（Entity）

实体的回调参数通常是 `entity: Entity`（实体对象）。

| 事件 | 说明 |
|------|------|
| `entitySpawn` | 新实体生成 |
| `entityGone` | 实体消失 |
| `entityMoved` | 实体移动 |
| `entityUpdate` | 实体更新 |
| `entityDead` | 实体死亡 |
| `entityHurt` | 实体受伤（参数含 `source: Entity` 伤害来源） |
| `entitySwingArm` | 实体挥动手臂 |
| `entityCrouch` | 实体蹲下 |
| `entityUncrouch` | 实体站起 |
| `entitySleep` | 实体睡觉 |
| `entityWake` | 实体醒来 |
| `entityEat` | 实体吃东西 |
| `entityEquip` | 实体更换装备 |
| `entityHandSwap` | 实体交换主副手物品 |
| `entityEffect` | 实体获得状态效果（参数含 `effect: Effect`） |
| `entityEffectEnd` | 实体状态效果结束 |
| `entityCriticalEffect` | 实体受到暴击 |
| `entityMagicCriticalEffect` | 实体受到魔法暴击 |
| `entityTaming` | 实体开始被驯服 |
| `entityTamed` | 实体被驯服 |
| `entityShakingOffWater` | 实体甩水 |
| `entityEatingGrass` | 羊吃草 |
| `entityElytraFlew` | 实体用鞘翅飞行 |
| `entityAttach` | 实体附着到载具（参数含 `vehicle: Entity`） |
| `entityDetach` | 实体脱离载具 |
| `entityAttributes` | 实体属性变化 |
| `itemDrop` | 实体掉落物品 |
| `playerCollect` | 玩家收集物品（参数 `collector, collected`） |
| `usedFirework` | 使用了烟花火箭 |

---

## 玩家（Player）

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `playerJoined` | 其他玩家加入 | `player: Player` |
| `playerUpdated` | 玩家信息更新 | `player: Player` |
| `playerLeft` | 玩家离开 | `player: Player` |

---

## 方块与世界

| 事件 | 说明 | 回调参数 |
|------|------|----------|
| `blockUpdate` | 任意方块更新 | `oldBlock: Block \| null, newBlock: Block` |
| `blockUpdate:(x, y, z)` | 指定坐标方块更新（需用实际坐标替换 x/y/z 注册） | `oldBlock, newBlock` |
| `blockEntityData` | 方块实体数据变化（如告示牌、箱子） | `block: Block \| null` |
| `signOpen` | 打开告示牌编辑界面 | `block: Block \| null` |
| `chunkColumnLoad` | 区块加载 | `point: Vec3` |
| `chunkColumnUnload` | 区块卸载 | `point: Vec3` |
| `diggingCompleted` | 挖掘完成 | `block: Block` |
| `diggingAborted` | 挖掘中断 | `block: Block` |
| `blockBreakProgressObserved` | 观察到方块被破坏的进度 | `block: Block, destroyStage: number` |
| `blockBreakProgressEnd` | 方块破坏进度结束 | `block: Block` |
| `pistonMove` | 活塞移动 | `block, isPulling: number, direction: number` |
| `chestLidMove` | 箱子盖开合 | `block, isOpen: number, block2: Block \| null` |
| `noteHeard` | 听到音符盒发声 | `block, instrument: Instrument, pitch: number` |

---

## 声音

| 事件 | 说明 | 回调参数 |
|------|------|----------|
| `soundEffectHeard` | 听到音效 | `soundName: string, position: Vec3, volume: number, pitch: number` |
| `hardcodedSoundEffectHeard` | 听到硬编码音效 | `soundId, soundCategory, position, volume, pitch` |

---

## 移动与物理

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `move` | 机器人移动 | `position: Vec3` |
| `forcedMove` | 被强制移动（如被击退/传送） | 无 |
| `mount` | 骑乘上载具 | 无 |
| `dismount` | 从载具下来 | `vehicle: Entity` |
| `physicsTick` | 物理更新（每个 tick） | 无 |
| `physicTick` | 物理更新（旧拼写别名） | 无 |

---

## 窗口与物品栏

| 事件 | 触发时机 | 回调参数 |
|------|----------|----------|
| `windowOpen` | 打开容器窗口（箱子/熔炉等） | `window: Window` |
| `windowClose` | 关闭容器窗口 | `window: Window` |
| `heldItemChanged` | 手持物品变化 | `newItem: Item \| null` |

---

## 睡眠

| 事件 | 说明 |
|------|------|
| `sleep` | 开始睡觉 |
| `wake` | 醒来 |

---

## 计分板（Scoreboard）

| 事件 | 说明 | 回调参数 |
|------|------|----------|
| `scoreboardCreated` | 计分板创建 | `scoreboard: ScoreBoard` |
| `scoreboardDeleted` | 计分板删除 | `scoreboard: ScoreBoard` |
| `scoreboardTitleChanged` | 计分板标题变化 | `scoreboard: ScoreBoard` |
| `scoreUpdated` | 分数更新 | `scoreboard: ScoreBoard, item: number` |
| `scoreRemoved` | 分数移除 | `scoreboard: ScoreBoard, item: number` |
| `scoreboardPosition` | 计分板显示位置变化 | `position: DisplaySlot, scoreboard: ScoreBoard` |

---

## 队伍（Team）

| 事件 | 说明 |
|------|------|
| `teamCreated` | 队伍创建 |
| `teamRemoved` | 队伍移除 |
| `teamUpdated` | 队伍更新 |
| `teamMemberAdded` | 队伍成员加入 |
| `teamMemberRemoved` | 队伍成员移除 |

---

## Boss 血条

| 事件 | 说明 |
|------|------|
| `bossBarCreated` | Boss 血条创建 |
| `bossBarDeleted` | Boss 血条删除 |
| `bossBarUpdated` | Boss 血条更新 |

---

## 其他

| 事件 | 说明 | 回调参数 |
|------|------|----------|
| `resourcePack` | 服务器请求加载资源包 | `url: string, hash?: string, uuid?: string` |
| `particle` | 收到粒子效果 | `particle: Particle` |
| `inject_allowed` | 允许注入（内部使用） | 无 |

---

## 补充：常用事件速记

```js
// 最常用的 5 个
bot.once('spawn', () => {})        // 上线，一般在这里开始做事
bot.on('chat', (u, m) => {})       // 有人说话
bot.on('playerJoined', (p) => {})  // 有人进服
bot.on('error', (e) => {})         // 出错
bot.on('end', (r) => {})           // 断开

// 方块更新监听指定坐标
bot.on('blockUpdate:(10, 64, 10)', (oldBlock, newBlock) => {
  console.log('(10,64,10) 从', oldBlock?.name, '变成', newBlock?.name)
})
```

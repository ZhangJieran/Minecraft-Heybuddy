# 项目简介绍

《我的世界》AI游戏伙伴。通过mineflayer将agent接入《我的世界》，能够读取游戏数据，并进行游戏操作
项目分为两个部分：
1. python端通过langchain langgraph实现agent
2. javascript端通过mineflayer实现游戏数据读取以及操作

# 技术方案

还未敲定，难点在于如何实现python与javascript的通信。


# Agent 部分

使用langgraph做事件循环

定义agent状态：
1. WAITING:此时agent无任何任务需要处理,静止等待
2. ACTING:agent收到玩家指令，正在根据指令做出行动
3. FREE: 当agent出于WAITING状态时概率触发，agent可自由探索世界,如果此时玩家输入指令,FREE状态应立即中断，转入ACTING


1. mineflayer端实时监听游戏聊天框,当聊天框内以`@`开头的为关键信息

2. 聊天框chat：
   玩家在聊天框输入 `@<agentName>:<command>`呼叫agent,仅带`@`的指令会被js端接收。`<agentName>`表示该命令因该交给哪个agent执行，`<command>`为玩家的指令
   e.g. 假设agent名为"Bob"，那么玩家可以输入 `@Bob:帮我砍点木头`, Bob会收到指令并执行。
   如果仅输入`帮我砍点木头`,由于不带`@`,不会被js端接收，agent自然收不到指令。如果是`@帮我砍点木头`,未指定agent,该命令无效
   这里我将指定All作为关键字，如果输入`@All:帮我砍点木头`,那么所有agent都会收到指令并执行。

3. 游戏内数据：
   js仅在监听到带`@`的指令时,agent应立即进入ACTING状态。
   当agent出于WAITING状态时，js应减少向agent发送游戏数据的频率。why?因为此时如果继续向agent-loop输入数据,agent需针对游戏数据做出判断，但此时它大概率判断不需做出任何行动，如此循环往复，太浪费token。
   什么时候进入FREE状态？
   当Agent处于WAITING状态时，根据低频发来的游戏数据自主判断。比如玩家给agent下达一个长期任务——保护村民。假设此时agent处于WAITING，但它发现有僵尸接近，于是它将立即进入FREE状态，自主决策，保护村民

4. 任务分类：
   1. LongTask：玩家在聊天框输入`@<agentName>:<command>%LongTask`或简写`@<agentName>:<command>%LT`示例：`@Bob:如果农田里的庄稼熟了，你就帮我采集放到箱子里%LongTask`。给agent分派长期任务，该任务永不过期，永没有完成的时候，agent应根据游戏数据自主判断此时是否应执行LongTask,也就是进入ACTING状态。
   
   2. TempTask：玩家给agent下达一个短期任务，比如`@Bob:帮我砍点木头%TempTask`,或缩写成`@Bob:帮我砍点木头%TT`
   
   3. 如果`@`未指定`%`后缀，如 `@Bob:帮我砍点木头` 默认是TempTask


# 代码规范

确保代码可读性高，不要重复造轮子，提高代码复用率

函数，类命名用大驼峰。变量命名用小驼峰
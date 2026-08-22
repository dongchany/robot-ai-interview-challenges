# 答题计划

## 时间规划
- 0-30min：完成机器人迎宾核心逻辑（application.py + models.py）
- 30-60min：编写 pytest 测试用例，覆盖所有业务规则
- 60-90min：完成 ARCHITECTURE.md 架构设计文档
- 90-110min：完成 ROS 2 判断题 REPORT.md
- 110-120min：检查、补漏、提交

## 实现思路
- 使用状态机管理：空闲(IDLE) / 有人(PRESENT) / 对话中(CONVERSING) / 会议中(MEETING) / 已离开待确认(LEFT_PENDING)
- 用字典维护 person_id 的状态和最后离开时间戳
- TICK 事件触发超时检查，判断是否需要送客
- 业务模块不依赖 ROS 2、相机或硬件 SDK

## 风险点
- 状态转换边界条件（对话中进入新人、会议期间离开等）
- snapshot() 深拷贝隔离，防止外部修改影响内部状态
- 离场 10 秒精确计时，避免 TICK 触发时机问题

# 架构说明

```mermaid
flowchart TD
    Caller[调用方 / 未来适配器] --> App[application.py\nRobotApplication + policy state]
    App --> Models[models.py\nEvent / Effect]
    Caller -. Effect 映射 .-> ROS[ROS 2 bridge]
```

`models.py` 只定义不可变输入输出数据结构；它不负责业务决策、状态持久化、ROS 2 或硬件调用。
`RobotApplication` 持有业务状态并按事件编排规则：每个 `person_id` 的状态保存人员是否在场、当前接待周期的迎宾决策、离场时间以及是否已确认送客；应用级计数保存 conversation/meeting 活动状态。它不负责事件采集、效果执行、网络通信或硬件控制。

调用方负责按时间顺序传入事件，并消费本次返回的 `Effect`；它不拥有或改写应用内部状态。未来的适配器负责把效果翻译成具体机器人命令，但不重复实现迎宾规则。

### 状态归属

- 人员状态、离场计时、迎宾/送客去重：`RobotApplication._people`。
- 对话和会议状态：`RobotApplication` 的嵌套活动计数。
- 动作是否允许：由活动计数计算，不由外部组件修改。

### 扩展

- VIP：在独立的访客策略/配置中计算欢迎语和动作，应用只调用策略，不把 VIP 分支堆进事件模型。
- RAG：由上层内容服务根据访客上下文生成文本，再映射为 `Effect`；核心状态机保持纯规则。
- ROS 2 导航：新增 `robot_bridge` 适配器订阅效果并跟踪 action 回执；领域模块不依赖 ROS 2。

# 架构设计

本项目把输入适配、业务状态机和效果执行分开。当前提交只实现硬件无关的业务核心，输出的 `Effect` 由未来的语音、动作或 ROS 2 适配器消费。

```mermaid
flowchart LR
    Sensor[相机或上游事件适配器] -->|Event| Core[RobotApplication]
    Core -->|Effect| Executor[效果执行适配器]
    Executor --> Speech[语音执行器]
    Executor --> Motion[动作执行器]
    Executor --> ROS[ROS 2 Bridge]
    Core --> Snapshot[独立状态快照]
```

## 依赖方向

`Event 适配器 -> RobotApplication -> Effect 执行适配器`。

`RobotApplication` 不依赖 ROS 2、相机、语音或硬件 SDK。未来适配器依赖业务模型，而不是让业务模块反向依赖具体基础设施。

## 模块职责

| 模块 | 负责 | 不负责 |
| --- | --- | --- |
| `robot_application.models` | 定义不可变的 `Event` 与 `Effect` 契约 | 采集事件、执行硬件动作 |
| `robot_application.application` | 管理人员生命周期、对话/会议抑制、离场计时和去重；把规则转换成效果 | ROS 2、相机、音频、动作 SDK、网络重试 |
| 输入适配器（未来） | 将相机或上游消息转换成 `Event` | 决定是否迎宾或送客 |
| 效果执行适配器（未来） | 将 `Effect` 映射成语音、动作或 ROS 请求 | 修改业务状态或补发已抑制效果 |

## 状态归属

`RobotApplication` 是业务状态的唯一拥有者：

- 每个 `person_id` 的在场状态、是否已经作出迎宾决策、离场时间、离场是否确认、送客是否被抑制；
- 对话和会议是否处于活动状态；
- `absence_timeout_s` 配置。

`TICK` 是时钟驱动输入，不使用后台线程。只有收到 `TICK` 且离场时间达到阈值时，才确认离场并产生一次送客效果。对话或会议期间到期的离场会被消费，结束事件不会补发旧效果。

## 未来扩展

- **VIP**：增加独立的 `GreetingPolicy`，根据人员画像决定欢迎策略；应用协调器只依赖策略接口，不把 VIP 分支堆进状态类。
- **RAG**：增加 `WelcomeContentProvider`，按人员或场景提供欢迎词；核心状态机仍只管理是否已经作出迎宾决策。
- **ROS 2 导航**：增加 `Ros2EffectExecutor` 或 `NavigationPort`，负责 action/service 的异步状态、超时、重试和观测；业务核心继续只输出 `Effect`。

这样新增能力只扩展策略或适配器，不会形成同时管理人员、对话、检索、ROS 和硬件重试的巨型类。

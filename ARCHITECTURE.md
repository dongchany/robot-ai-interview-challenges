# 架构设计

## 模块图与依赖方向

```mermaid
flowchart LR
    T[tests] --> A[robot_application.application]
    A --> M[robot_application.models]
```

依赖方向保持单向：测试依赖业务应用，业务应用依赖数据模型。业务模块不依赖 ROS 2、相机或硬件 SDK。

## 模块职责

### `robot_application.models`

负责定义不可变输入事件 `Event`、不可变输出效果 `Effect` 和状态枚举 `State`。不负责状态转换、外部 I/O 或机器人动作执行。

### `robot_application.application`

负责接收事件、更新状态、生成当前事件的新效果，并返回与内部状态隔离的快照。不直接调用 ROS 2、相机、语音、RAG 或硬件接口。

### `tests`

负责验证业务规则、边界情况、效果内容和快照隔离，不包含生产业务逻辑。

## 状态归属

| 状态信息 | 所有者 | 表示方式 |
|---|---|---|
| 当前人员 | `RobotApplication` | `person_id` |
| 接待阶段 | `RobotApplication` | `state` |
| 对话是否进行中 | `RobotApplication` | `_conversation_active` |
| 离场时间 | `RobotApplication` | `last_leave_time` |
| 离场超时配置 | `RobotApplication` | `absence_timeout_s` |
| 迎宾与送客去重 | `RobotApplication` | 状态转换和离场时间清理 |
| 会议状态 | 当前未实现 | 在 `REPORT.md` 中列为未完成项 |

## 后续扩展边界

- VIP：增加独立的人员策略或欢迎语策略，不把识别规则写入状态机分支。
- RAG：增加独立的对话服务，不让状态机直接依赖向量库或模型 SDK。
- ROS 2 导航：增加效果执行适配器，将 `Effect` 转换为 ROS 2 请求；业务状态机仍只产生效果。

这些扩展通过独立策略或适配器接入，避免继续扩大 `RobotApplication` 的职责。

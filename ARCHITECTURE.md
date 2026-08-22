# 架构说明

## 模块图

```mermaid
flowchart TD
    Tests[tests] --> API[robot_application public API]
    API --> Application[application.py]
    API --> Models[models.py]
    Application --> Models
    FutureAdapters[Future ROS 2 / camera / hardware adapters] --> API
```

依赖方向保持从外部适配层指向纯业务模块。`robot_application` 不导入 ROS 2、相机 SDK 或硬件 SDK。

## 模块职责

- `robot_application/models.py`：定义不可变输入事件 `Event` 和输出效果 `Effect`。
- `robot_application/application.py`：实现 `RobotApplication` 状态机，处理事件、维护接待状态，并返回当前事件新产生的效果。
- `robot_application/__init__.py`：暴露稳定导入入口。
- `tests/`：通过公共 API 验证业务规则，不依赖内部字段实现。

业务模块只负责判断“应该产生什么效果”，不负责执行真实机器人动作、播放语音、读取相机或调用 ROS 2 action。

## 状态归属

`RobotApplication` 拥有人、对话、会议、计时和去重状态：

- `present_people`：当前仍被认为在场的人员集合。
- `reception_active`：是否处于同一次接待过程。
- `pending_absence_started_at`：所有人员离开后等待 10 秒确认的起始时间。
- `conversation_active` / `meeting_active`：对话或会议抑制状态。
- `farewell_sent`：同一次离场是否已经送客。

`snapshot()` 返回集合副本和普通值，外部修改快照不会影响内部状态。

## 未来扩展

- VIP：新增独立的 `GreetingPolicy` 或 `PersonProfileProvider`，由应用层查询策略，不把 VIP 分支堆进事件分发。
- RAG：新增 `ConversationService`，只在对话场景生成内容；迎宾状态机仍只接收开始/结束事件。
- ROS 2 导航和动作：新增 `RobotEffectAdapter`，把 `Effect("ROBOT_ACTION", "wave_hand", ...)` 转换为 ROS 2 action 请求。业务模块不直接依赖 ROS 2。

这样可以保持核心状态机小而可测，外部能力通过适配器接入。

# 架构说明

## 1. 模块图及依赖方向

```mermaid
flowchart TD
    Tests[tests/] --> App[application.py]
    App --> Models[models.py]
    App --> Effects[effects.py]
    App --> Presence[domain/presence.py]
    App --> Activity[domain/activity.py]
    App --> Reception[domain/reception.py]
    Effects --> Models
```

依赖方向：**测试 → 应用入口 → 领域状态 / 效果构造 → 公共模型**。领域模块之间不互相引用，由 `RobotApplication` 统一编排。

## 2. 各模块职责

| 模块 | 负责 | 不负责 |
| --- | --- | --- |
| `models.py` | 定义 `Event`、`Effect` 数据结构 | 业务逻辑 |
| `application.py` | 接收事件、更新状态、返回本次新效果 | 具体动作文案、硬件调用 |
| `domain/presence.py` | 在场状态、离场时刻 | 计时阈值、迎宾去重 |
| `domain/activity.py` | 对话 / 会议抑制标志 | 人员跟踪 |
| `domain/reception.py` | 本轮迎宾 / 送客是否已发生 | 判断 10 秒超时 |
| `effects.py` | 构造标准效果列表 | 状态变更 |

## 3. 状态归属

| 状态 | 所有者 |
| --- | --- |
| 人员是否在场、`left_at` | `PresenceTracker` |
| 对话 / 会议进行中 | `ActivityTracker` |
| 已迎宾 / 已送客（去重） | `ReceptionTracker` |
| 离场超时阈值（10s） | `RobotApplication` 构造参数 |
| 超时判定（`TICK` 时 `now - left_at >= timeout`） | `RobotApplication._handle_tick` |

## 4. 未来扩展

### VIP 迎宾

- 新增 `domain/vip_policy.py`，根据 `person_id` 返回不同效果模板
- `effects.py` 增加 `build_vip_greeting_effects(person_id)`
- `RobotApplication` 在 `_handle_person_entered` 中查询 policy，**不**把 VIP 逻辑塞进 `PresenceTracker`

### RAG 对话

- 新增 `conversation/rag_service.py`，仅在 `CONVERSATION_STARTED` 后由上层订阅
- `ActivityTracker` 仍只负责「抑制标志」，RAG 检索与生成在独立服务

### ROS 2 导航

- 新增 `adapters/ros_bridge.py`，将 `Effect` 转为 action / service 请求
- 业务层继续输出 `Effect`，**不** import `rclpy`
- Bridge 负责重试、超时、action server 有无等运行时问题

```mermaid
flowchart LR
    App[RobotApplication] --> Effects[Effect 列表]
    Effects --> Bridge[ros_bridge]
    Bridge --> ROS2[ROS 2 Action/Service]
    App --> VIP[vip_policy]
    Conv[rag_service] --> Activity[ActivityTracker 标志]
```

这样避免「上帝类」：`RobotApplication` 保持编排角色，策略与基础设施外置。

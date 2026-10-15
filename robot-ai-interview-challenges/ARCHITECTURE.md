# Architecture

## Module Overview

```
robot_application/
├── models.py      # Data models (Event, Effect)
├── application.py # Core business logic (RobotApplication)
tests/
├── test_robot_application.py
```

## Module Responsibilities

### `models.py`
- **负责**: 定义 `Event` 和 `Effect` 数据类
- **不负责**: 业务逻辑、状态管理

### `application.py`
- **负责**: 事件处理、状态管理、效果生成
- **不负责**: 硬件交互、ROS 2 通信、持久化

## State Ownership

`RobotApplication` 拥有所有状态（通过内部 `_State` dataclass）：

| 状态 | 类型 | 说明 |
|------|------|------|
| `present` | `set[str]` | 当前在场人员 ID |
| `session_active` | `bool` | 是否处于活跃会话 |
| `greeted` | `bool` | 本次会话是否已迎宾 |
| `conversation_active` | `bool` | 对话是否进行中 |
| `meeting_active` | `bool` | 会议是否进行中 |
| `absent_since` | `float \| None` | 最近离场时间戳 |
| `farewell_sent` | `bool` | 本次离场是否已送客 |

## Dependency Direction

```
models.py ← application.py ← (外部调用者)
```

- `application.py` 依赖 `models.py`
- 外部调用者依赖 `application.py`
- 无反向依赖、无循环依赖

## 扩展方向

### VIP 支持
新增 `VipGreetingStrategy` 实现不同迎宾逻辑，通过策略模式注入 `RobotApplication`。

### RAG 集成
新增 `ConversationEnhancer`，在 `CONVERSATION_STARTED` 时注入上下文，不修改核心状态机。

### ROS 2 导航
新增 `RosBridge` 适配器层，将 `Effect` 转换为 ROS 2 action/service 调用，核心模块保持零 ROS 依赖。

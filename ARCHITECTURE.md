# 架构设计 — 简化机器人迎宾应用

## 1. 模块图及依赖方向

```mermaid
graph TD
    External[外部调用方 / ROS 2 节点 / 硬件适配层]
    App[RobotApplication<br/>application.py]
    Handlers[handlers/ 事件处理器族]
    State[ApplicationState<br/>state.py]
    Models[Event / Effect<br/>models.py]

    External -->|调用| App
    App -->|分发事件| Handlers
    App -->|持有| State
    Handlers -->|读写| State
    Handlers -->|依赖| Models
    App -->|依赖| Models
    State -->|依赖| Models

    style Models fill:#e8f5e9,stroke:#4caf50
    style State fill:#fff3e0,stroke:#ff9800
    style Handlers fill:#e3f2fd,stroke:#2196f3
    style App fill:#f3e5f5,stroke:#9c27b0
```

**依赖方向总结**（自上而下，绝不反向）：

```
外部层 → RobotApplication → handlers/ → state.py → models.py
```

- `models.py` 是最底层，零依赖，只定义不可变数据类。
- `state.py` 依赖 `models.py`，封装所有可变状态。
- `handlers/` 依赖 `state.py` 和 `models.py`，每个处理器只负责一类事件。
- `application.py` 依赖以上全部，负责编排和对外接口。
- 外部（ROS 2 / 相机 / 硬件）只依赖 `application.py` 的公共接口，业务模块不反向依赖硬件。

---

## 2. 各模块职责边界

### 2.1 `models.py` — 纯数据模型

| 负责 | 不负责 |
|------|--------|
| 定义 `Event`（输入事件，frozen dataclass） | 任何业务逻辑 |
| 定义 `Effect`（输出效果，frozen dataclass） | 状态管理 |
| 提供类型安全的事件/效果载体 | 事件分发、效果执行 |

### 2.2 `state.py` — 内部状态容器

| 负责 | 不负责 |
|------|--------|
| 持有所有可变字段（在场、对话、会议、离场计时、去重） | 事件处理决策 |
| 提供语义化的状态转换方法（`begin_new_visit` / `cancel_departure` / `mark_left`） | 产生 Effect |
| 提供 `to_snapshot()` 返回值拷贝，保证外部不可篡改 | 时间判断、超时计算 |

### 2.3 `handlers/` — 事件处理器族

每个处理器遵循 `EventHandler` 协议（`can_handle` + `handle`），只关心自己负责的事件类型。

| 处理器 | 负责 | 不负责 |
|--------|------|--------|
| `PresenceHandler` | PERSON_ENTERED / PERSON_LEFT 的在场逻辑、迎宾决策、短时返回处理 | 对话/会议状态、超时计时 |
| `ConversationHandler` | 维护 `in_conversation` 标志 | 任何效果输出、在场判断 |
| `MeetingHandler` | 维护 `in_meeting` 标志 | 任何效果输出、在场判断 |
| `TickHandler` | 离场超时检测、送客触发、同次离场去重 | 在场变更、对话/会议 |

**关键设计**：对话/会议处理器只维护标志位，实际的"抑制"逻辑由 `PresenceHandler` 和 `TickHandler` 在决策时调用 `state.is_busy()` 统一判断。这样新增一种"忙碌上下文"（如电话中）只需新增一个标志位和一个处理器，不需要改现有抑制逻辑。

### 2.4 `application.py` — 编排与对外入口

| 负责 | 不负责 |
|------|--------|
| 持有 `ApplicationState` 实例 | 具体事件的业务逻辑 |
| 维护处理器注册表，按 `event_type` 分发 | 直接操作状态字段 |
| 实现 `handle_event()` / `snapshot()` 公共接口 | 效果执行（只输出 Effect，由外部执行） |
| 提供 `register_handler()` 扩展点 | 硬件交互、ROS 2 通信 |

---

## 3. 状态所有权

所有状态集中由 `ApplicationState` 持有，`RobotApplication` 是其唯一所有者。各处理器通过方法调用读写状态，不持有状态引用的副本。

| 状态维度 | 字段 | 写入者 | 读取者 |
|----------|------|--------|--------|
| **在场** | `is_person_present` | PresenceHandler | PresenceHandler, TickHandler |
| **迎宾去重** | `has_greeted` | PresenceHandler | PresenceHandler |
| **对话** | `in_conversation` | ConversationHandler | PresenceHandler, TickHandler（via `is_busy()`） |
| **会议** | `in_meeting` | MeetingHandler | PresenceHandler, TickHandler（via `is_busy()`） |
| **离场计时** | `left_timestamp` | PresenceHandler（写入）, TickHandler（读取判断） | TickHandler |
| **送客去重** | `farewell_done` | TickHandler | TickHandler, PresenceHandler（via `is_in_departure_window()`） |
| **配置** | `absence_timeout_s` | RobotApplication（初始化） | TickHandler |

**为什么集中持有？**
- 规则之间存在交叉（如对话期间抑制迎宾和送客），集中状态便于统一查询 `is_busy()`。
- `snapshot()` 只需从一个对象导出，保证一致性。
- 避免处理器之间通过副作用隐式通信，所有状态变更都经过 `ApplicationState` 的语义化方法。

---

## 4. 未来扩展：VIP / RAG / ROS 2 导航

核心原则：**通过新增处理器或装饰器扩展，不修改现有类，不形成大类。**

### 4.1 增加 VIP 迎宾

**方案**：新增 `VIPPresenceHandler`，通过 `register_handler()` 插入到链首。

```mermaid
graph LR
    Event[PERSON_ENTERED] --> VIP[VIPPresenceHandler<br/>新增]
    VIP -->|非 VIP 或降级| Base[PresenceHandler<br/>现有]
    VIP -->|VIP| EffectVIP[VIP 专属效果]
```

- `VIPPresenceHandler.can_handle()` 检查 `person_id` 是否在 VIP 列表中。
- VIP 时输出专属效果（如鞠躬 + 尊称），并标记 `has_greeted=True` 阻止基础处理器重复迎宾。
- 非 VIP 时返回空列表，事件继续由 `PresenceHandler` 处理。
- **现有代码零修改**，VIP 逻辑完全隔离在新文件中。

### 4.2 增加 RAG 对话增强

**方案**：RAG 作为独立服务，由 `ConversationHandler` 在对话开始/结束时调用，或新增 `RAGConversationHandler` 装饰。

```mermaid
graph LR
    ConvEvent[CONVERSATION_STARTED] --> ConvH[ConversationHandler<br/>现有：维护标志]
    ConvEvent --> RAGH[RAGConversationHandler<br/>新增：调用 RAG 服务]
    RAGH -->|HTTP/gRPC| RAGSvc[RAG 服务<br/>外部进程]
```

- RAG 服务是外部依赖，通过接口（Protocol）注入，业务模块不直接依赖具体 RAG 实现。
- `RAGConversationHandler` 可以在对话开始时加载知识库上下文，结束时归档，输出 `Effect`（如 speech）。
- 对话抑制逻辑（`is_busy()`）无需改动，因为 RAG 处理器不改变 `in_conversation` 标志的语义。

### 4.3 增加 ROS 2 导航

**方案**：ROS 2 作为**外部执行层**，订阅 `Effect` 并转化为硬件动作，业务模块完全不感知。

```mermaid
graph TD
    App[RobotApplication<br/>业务层] -->|输出 Effect| Exec[EffectExecutor<br/>适配层]
    Exec -->|ROS 2 msg| Nav[导航节点]
    Exec -->|ROS 2 msg| Arm[机械臂节点]
    Exec -->|ROS 2 msg| Speaker[语音节点]
    Sensor[相机/雷达<br/>硬件] -->|ROS 2 msg| Adapter[事件适配器]
    Adapter -->|Event| App
```

- **输入侧**：新增 `EventAdapter`（ROS 2 节点），将传感器消息转换为 `Event` 调用 `handle_event()`。
- **输出侧**：新增 `EffectExecutor`（ROS 2 节点），订阅 `Effect` 列表，按 `effect_type` 分发到对应硬件（`action`→机械臂/导航，`speech`→TTS）。
- 业务模块只认识 `Event` / `Effect`，**不 import 任何 rclpy 或硬件 SDK**。
- 未来更换硬件平台（如从 ROS 2 换为 DDS 直接通信）只需替换适配层，业务逻辑不变。

### 4.4 避免大类的总结

| 扩展需求 | 做法 | 修改的文件 |
|----------|------|-----------|
| VIP 迎宾 | 新增 `VIPPresenceHandler`，`register_handler()` 注册 | 新增 1 个文件 |
| RAG 对话 | 新增 `RAGConversationHandler` + RAG 服务接口 | 新增 1-2 个文件 |
| ROS 2 导航 | 新增 `EventAdapter` / `EffectExecutor` 适配层 | 新增外部节点，业务零修改 |
| 新事件类型 | 新增对应 Handler，注册到应用 | 新增 1 个文件 |
| 新"忙碌"上下文 | 新增标志 + Handler，`is_busy()` 自动覆盖 | 修改 state.py + 新增 Handler |

`RobotApplication` 始终只做**编排**（持有状态、分发事件、提供扩展点），不包含任何具体业务规则，因此不会随功能增加而膨胀。

# ARCHITECTURE — 机器人 AI 应用工程师 · 第一轮

## 1. Architecture Overview

```text
External Event Source
        |
        v
  RobotApplication
        |
        v
 State Transition
        |
        v
 Effect Opportunity
        |
        v
 Suppression Gate
        |
        v
     Effect[]
        |
        v
External Effect Executor / Adapter
   |        |         |
 ROS 2    Speech   Navigation / Robot SDK
```

核心 `RobotApplication` 只维护业务状态并返回 Effect，不执行物理动作，也不直接依赖 ROS 2、相机或硬件 SDK。这样业务规则可以在没有真实机器人的环境中确定性测试。

## 2. State Ownership

状态分为两个正交维度。

### Reception lifecycle

拥有：

- `reception_state`: `IDLE / PRESENT / LEFT_PENDING`
- `left_at`: 离场时间戳

### Interaction suppression

拥有：

- `conversation_active`
- `meeting_active`

conversation / meeting 不是 reception lifecycle 的额外状态。如果将它们组合成 `PRESENT_CONVERSATION`、`LEFT_MEETING` 等，会造成不必要的状态组合爆炸；独立 bool 更直接表达“当前是否允许交付 Effect”。

## 3. Reception State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PRESENT : PERSON_ENTERED / welcome opportunity
    PRESENT --> PRESENT : PERSON_ENTERED / no-op
    PRESENT --> LEFT_PENDING : PERSON_LEFT / left_at=t
    LEFT_PENDING --> PRESENT : PERSON_ENTERED / same session
    LEFT_PENDING --> IDLE : TICK && elapsed >= timeout / farewell opportunity
```

关键语义：

- **`IDLE → PRESENT`** 是唯一会创建 welcome opportunity 的迁移，所以同一 reception session 不需要额外的迎宾去重 flag。
- **`PRESENT → LEFT_PENDING`** 只记录离场，不立即送客。
- **`LEFT_PENDING → PRESENT`** 表示在 confirmed departure 前返回，仍属于原 session，不重新迎宾。
- **`LEFT_PENDING → IDLE`** 是唯一会创建 farewell opportunity 的迁移，所以不需要 `farewell_sent` flag；迁移完成后重复 `TICK` 已不满足条件。

## 4. Effect Opportunity vs Effect Delivery

状态机先决定当前事件是否形成业务上的 Effect opportunity，再通过 suppression gate 决定是否真的返回：

```text
suppressed = conversation_active OR meeting_active
```

若 suppressed，则 Effect 被直接 **DROP**：

- 不进入队列；
- 不 retry；
- 不在 `CONVERSATION_ENDED / MEETING_ENDED` 后 replay。

状态迁移本身不被 suppression 阻止。

### Example A — welcome 被抑制

```text
CONVERSATION_STARTED
PERSON_ENTERED
CONVERSATION_ENDED
```

`PERSON_ENTERED` 仍执行 `IDLE → PRESENT`，welcome Effect 被丢弃。结束 conversation 后没有补发；因为状态已经是 `PRESENT`，后续重复 `PERSON_ENTERED` 也不会重新产生 welcome。

### Example B — farewell 被抑制

```text
PERSON_ENTERED
PERSON_LEFT
CONVERSATION_STARTED
TICK at >= timeout
CONVERSATION_ENDED
```

`TICK` 仍执行 `LEFT_PENDING → IDLE`，farewell 被丢弃。session 已结束，conversation 结束后不补发。下一次 `PERSON_ENTERED` 是新 session，可以正常迎宾。

## 5. Event Processing Order

```text
1. Classify event
2. Apply state transition
3. Determine Effect opportunity
4. Apply suppression gate
5. Return only Effects caused by this event
```

suppression 放在状态迁移之后，是为了避免对话/会议期间出现“人员状态被冻结”的错误。例如 conversation 期间的 `PERSON_LEFT` 仍必须开始离场计时；满足条件的 `TICK` 仍必须结束 reception session。

## 6. Timing Semantics

系统是 event-driven，不根据墙钟自行改变状态。离场确认只在同时满足以下条件时发生：

```text
reception_state == LEFT_PENDING
AND TICK arrives
AND tick.timestamp - left_at >= absence_timeout_s
```

因此如果：

```text
PERSON_LEFT at 5
PERSON_ENTERED at 20
```

中间没有 `TICK`，系统没有执行 confirmed-departure transition，仍走 `LEFT_PENDING → PRESENT`，视为同一 session。这是依据题目“由 TICK 触发送客”的事件驱动语义做出的明确 assumption。

## 7. Snapshot Boundary

`snapshot()` 是只读观察边界。实现每次返回新的 dict，当前字段值均为字符串、浮点/`None`、布尔值等不可变基础类型，因此调用方修改返回对象不会影响 `RobotApplication` 的内部状态。

## 8. Module Responsibilities and Dependency Direction

| 模块 | 负责 | 不负责 |
|---|---|---|
| `models.py` | 公共 `Event` / `Effect` frozen dataclass | 业务决策 |
| `constants.py` | 内部事件/effect 字符串、状态标签、snapshot 键 | 可变状态、I/O |
| `application.py` | reception lifecycle、suppression、Effect 决策、公共接口 | ROS 2 / camera / hardware SDK |
| `tests/` | 从公共接口验证业务契约 | 私有方法/内部模块结构 |
| external adapter（未来） | 将 Effect 翻译为真实执行调用 | reception 业务状态 |

当前代码依赖方向保持简单：

```text
application.py → constants.py
application.py → models.py
```

外围基础设施依赖核心输出的 Effect，而不是让核心 Application 反向依赖 ROS 2。

## 9. Future Extensions

### VIP

当需要 VIP 个性化欢迎时，在 welcome opportunity 的 policy 层引入 visitor context / strategy，而不是修改基础 presence 生命周期。只有明确出现多人并发需求时，才把单一 reception context 升级为 `person_id → per-session state`。

### RAG

RAG 是 conversation/content capability，不属于 presence 状态机。可以由 conversation service 在需要回答内容时调用 RAG；reception lifecycle 只关心“是否在场、是否处于离场确认阶段”。

### ROS 2 Navigation

```text
Navigation Effect
      ↓
Navigation Adapter
      ↓
ROS 2 Action Client
```

`RobotApplication` 只产生导航意图，adapter 负责 ROS 2 goal、result、timeout、retry 等基础设施行为。

## 10. Trade-offs

- **single reception context**：原题没有定义多人并发规则，避免自行扩展语义。
- **显式三态 FSM**：状态迁移本身同时提供 welcome/farewell 幂等性。
- **最小可变状态**：仅 4 个业务字段，没有派生/重复 flag。
- **no effect queue**：严格符合“抑制期间不输出，结束后不补发”。
- **infrastructure decoupling**：业务逻辑可独立测试，未来 VIP、RAG、Navigation 均有清晰接入点。

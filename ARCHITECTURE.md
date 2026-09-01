# ARCHITECTURE

## 1. 模块图与依赖方向

```mermaid
flowchart TB
    subgraph 外部
        IN[事件源\n相机 / 传感器]
        OUT[效果出口\nROS 2 bridge / 语音]
    end

    IN -->|Event| APP
    APP -->|Effect| OUT

    subgraph robot_application
        APP[application.py\nRobotApplication]
        ENG[engine.py\nState + reduce]
        MOD[models.py\nEvent / Effect]
    end

    APP -->|delegates| ENG
    APP --> MOD
    ENG --> MOD
```

依赖方向严格单向：`application -> engine -> models`，`models` 不依赖任何内部模块。业务模块不直接依赖 ROS 2、相机或硬件 SDK，外部系统只通过 `Event` / `Effect` 与包交互。

## 2. 各模块负责什么、不负责什么

| 模块 | 负责 | 不负责 |
| --- | --- | --- |
| `models.py` | 定义 `Event`（输入）与 `Effect`（输出）两种不可变数据 | 任何逻辑、I/O |
| `engine.py` | 状态机与业务规则：纯函数 `reduce(state, event, timeout)` | 存储、I/O、外部系统调用 |
| `application.py` | 持有当前 `State`，把事件转交给引擎，暴露 `handle_event` / `snapshot` | 业务逻辑本身 |

`handle_event()` 只返回本次事件新产生的效果；`snapshot()` 返回新建的 `dict`，外部修改不会影响内部状态。

## 3. 状态归属

| 状态 | 归属 | 说明 |
| --- | --- | --- |
| 人（presence / person_id） | `engine.State.presence`、`person_id` | 前台是否有人、是谁，及所处阶段 |
| 对话（conversation_active） | `engine.State` | 是否对话中 |
| 会议（meeting_active） | `engine.State` | 是否会议中 |
| 计时（left_at） | `engine.State` | 离场时间戳，供 `TICK` 判 10 秒 |
| 去重 | 由状态转移天然保证 | `present` 不重复迎宾，`departing->gone` 只发生一次送客 |

所有状态集中在一个不可变 `State` 值中，由 `RobotApplication` 持有唯一一份可变引用；`engine.reduce` 是纯函数，因此没有全局可变状态。

## 4. 未来扩展

原则：**用组合而非继承，用端口适配而非堆大类**。当前 `RobotApplication` 已是薄壳，新增能力不往它身上加逻辑。

- **VIP 识别**：新增一个 `vip` 能力模块，订阅 `PERSON_ENTERED` 事件、读取 `person_id`，独立产生额外 `Effect`（如 VIP 专属欢迎语）。它作为 `engine` 之外的一个纯策略，`RobotApplication` 把事件分发给多个能力并合并效果，而不改变现有状态机。
- **RAG 问答**：新增 `rag` 模块，仅在 `conversation_active` 期间接收对话事件、返回 `SPEECH` 效果。它依赖外部检索接口，通过注入的端口（`RagClient` 协议）接入，业务层不感知实现。
- **ROS 2 导航**：新增 `navigation` 端口，把 `Effect(effect_type="ROBOT_ACTION", ...)` 翻译成 ROS 2 action 目标。`RobotApplication` 只产出平台无关的 `Effect`，由 `robot_bridge` 负责翻译，二者不互相依赖。

这样 VIP、RAG、导航各自是独立小模块，通过事件/效果总线与端口组合，避免形成一个大类。

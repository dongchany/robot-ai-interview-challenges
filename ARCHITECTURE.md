# 架构设计（ARCHITECTURE）

## 1. 模块图及依赖方向

```mermaid
flowchart TD
    Caller[调用方 / 测试] -->|handle_event&#40;Event&#41;| RobotApplication

    subgraph application.py
        RobotApplication[RobotApplication<br/>业务规则 / 状态机]
    end

    subgraph state.py
        ReceptionState[ReceptionState<br/>可变状态 + snapshot 隔离]
    end

    subgraph models.py
        Event[Event]
        Effect[Effect]
    end

    RobotApplication -->|读写状态| ReceptionState
    RobotApplication -->|消费| Event
    RobotApplication -->|构造| Effect
```

依赖方向（箭头 = “依赖”）：

- `application.py` 依赖 `models.py`、`state.py`；
- `state.py` 只依赖标准库，不依赖任何业务模块；
- `models.py` 只依赖标准库，不依赖任何业务模块。

为什么这样依赖：

- `Event`/`Effect` 是纯数据值对象（`frozen=True`），放在最底层，让上下层都能安全引用；
- `ReceptionState` 只负责“保存状态 + 提供隔离快照”，不含规则，因此也不向上依赖；
- `RobotApplication` 是唯一知道“规则”的地方，向下依赖数据和状态。

哪些模块不能反向依赖：`models.py` 和 `state.py` 不得 import `application.py`（否则状态/数据会与规则耦合，无法独立复用与测试）。

## 2. 模块职责

| 模块 | 负责 | 不负责 |
|------|------|--------|
| `models.py` | 定义 `Event`（输入）与 `Effect`（输出）两个不可变值对象 | 不处理任何事件、不保存运行状态 |
| `state.py` | 保存 6 项运行状态；`snapshot()` 返回与内部无共享引用的快照 | 不判断何时迎宾/送客，不产生 `Effect` |
| `application.py` | 实现六条业务规则；把事件转成本次事件新产生的 `Effect` | 不直接依赖 ROS 2 / 相机 / 硬件 SDK；不做 I/O |

## 3. 状态归属

| 状态 | 归属 | 字段 |
|------|------|------|
| 人员是否在场 | `ReceptionState` | `person_present` |
| 本轮接待是否已迎宾（含被抑制） | `ReceptionState` | `greeted` |
| 是否处于对话 | `ReceptionState` | `in_conversation` |
| 是否处于会议 | `ReceptionState` | `in_meeting` |
| 离场开始时间 | `ReceptionState` | `absent_since` |
| 本次离场是否已送客（含被抑制） | `ReceptionState` | `farewell_sent` |
| 去重 | `RobotApplication` 用 `greeted` / `farewell_sent` 两个布尔做“本次接待/本次离场”的去重 | — |

为什么这么设计：

- 所有可变状态集中在一个 `ReceptionState` 对象中，`RobotApplication` 持有一个实例。这样“谁拥有状态”一目了然：状态只属于 `ReceptionState`，规则只属于 `RobotApplication`。
- 去重不单独建状态，而是复用 `greeted`（本次接待是否已迎宾）与 `farewell_sent`（本次离场是否已送客）两个标志，避免引入第三个维度。
- “被抑制也记为已处理”是去重的关键：迎宾/送客在对话或会议期间被抑制时，同样置位对应标志，从而保证“结束后不补发”。

## 4. 未来扩展

> 原则：新增能力时，不把逻辑继续堆进 `RobotApplication`，而是通过新的、单向依赖的边界接入。

- **VIP（个性化迎宾）**：在 `application.py` 的迎宾分支之前，新增一个 `GreetingPolicy` / `vip.py` 策略对象。`RobotApplication` 依赖该策略接口，策略内部根据 `person_id`（`Event` 已携带）决定迎宾语种/措辞。`RobotApplication` 只关心“拿到一组 `Effect`”，不关心 VIP 判定细节。

- **RAG（知识问答）**：与迎宾/送客正交，属于“对话期间”的能力。新增 `conversation/` 模块，在 `CONVERSATION_STARTED`/`CONVERSATION_ENDED` 之间接管交互；`RobotApplication` 只负责把“是否在对话中”的状态暴露出去，不 import RAG。RAG 通过事件或接口从外部接入，而非写进迎宾状态机。

- **ROS 2 导航**：业务核心继续不 import ROS 2。`RobotApplication` 只产出 `Effect`（如 `ROBOT_ACTION`）。新增一个独立的 `bridge` 层（如 `robot_bridge`）订阅/消费 `Effect`，把 `ROBOT_ACTION` 翻译成 ROS 2 action goal 发给机器人。依赖方向是 `bridge → Effect`，而 `Effect`/`application` 不依赖 `bridge`，因此换硬件/换中间件时业务核心不动。

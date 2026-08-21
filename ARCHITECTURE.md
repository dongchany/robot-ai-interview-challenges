# ARCHITECTURE.md

机器人迎宾应用（简化版）— 架构说明

## 1. 模块图与依赖方向

依赖方向严格自上而下（上层编排下层，下层不知道上层存在），
`models` 是所有人唯一依赖的底座，且**不依赖 ROS 2 / 相机 / 硬件 SDK**。

```mermaid
flowchart TD
    subgraph 接口层
        APP["application.py<br/>RobotApplication（门面/编排）"]
    end
    subgraph 领域层
        PRE["presence.py<br/>PresenceRegistry<br/>人员状态机 + 离场计时"]
        GATE["interaction.py<br/>InteractionGate<br/>对话/会议抑制窗口"]
        POL["policy.py<br/>GreetingPolicy（纯函数）<br/>意图 → Effect"]
    end
    subgraph 契约
        MOD["models.py<br/>Event / Effect / 常量"]
    end
    TEST["tests/（pytest）"]

    APP --> PRE
    APP --> GATE
    APP --> POL
    PRE --> MOD
    GATE --> MOD
    POL --> MOD
    APP --> MOD
    TEST --> APP
    TEST --> MOD
```

一次 `handle_event` 的数据流：

```mermaid
sequenceDiagram
    participant C as 调用方
    participant A as RobotApplication
    participant P as PresenceRegistry
    participant G as InteractionGate
    participant S as GreetingPolicy

    C->>A: Event(PERSON_ENTERED, t, id)
    A->>P: enter(id)
    P-->>A: 是否全新接待（ABSENT→PRESENT）
    A->>G: suppressed?
    alt 全新接待 且 未抑制
        A->>S: greet(id, t)
        S-->>A: [ROBOT_ACTION wave_hand, SPEECH 欢迎光临]
    else 其它
        A-->>C: []
    end
```

## 2. 各模块：负责 / 不负责

| 模块 | 负责 | 不负责 |
| --- | --- | --- |
| `models.py` | 定义 `Event` / `Effect` 冻结数据类与事件、效果类型常量 | 任何业务逻辑、任何状态 |
| `presence.py` | 每个人的 `ABSENT / PRESENT / LEFT_PENDING` 状态机；离场计时；`welcomed` 去重标志；`pending_departures()` 查询到期待确认者 | 不产生 Effect；不知道对话/会议存在；不做超时判定（只提供数据，阈值由调用方传入） |
| `interaction.py` | 对话/会议抑制窗口（嵌套计数），回答"当前是否抑制" | 不知道具体是哪种事件、不管人员、不产生 Effect |
| `policy.py` | 把"迎宾 / 送客"意图翻译成 `Effect` 序列（话术、动作编排） | 任何状态、任何判定（何时迎宾/送客由 Application 决定） |
| `application.py` | 事件分发与语义编排（"全新接待且未抑制才迎宾"）；`snapshot()` 组装为不可变结构 | 不亲自保存业务状态（只组合上面三个模块）；不知道 Effect 最终如何被执行（无 ROS / 硬件依赖） |

## 3. 状态归属（谁拥有什么）

| 状态 | 拥有者 | 说明 |
| --- | --- | --- |
| 人的在场/离场状态 | `PresenceRegistry`（按 person_id 一份） | `PersonState.state` |
| 离场计时（left_at） | `PresenceRegistry` | TICK 到达时由 Application 用 `absence_timeout_s` 判定 |
| 迎宾去重（welcomed） | `PresenceRegistry` | 迎宾只绑定 `ABSENT→PRESENT` 转移点，去重由状态机自然保证 |
| 对话/会议抑制 | `InteractionGate` | 嵌套计数，`>0` 即抑制 |
| 送客去重 | `PresenceRegistry` 的状态转移 | `LEFT_PENDING→ABSENT` 只发生一次，送客自然只触发一次 |
| 超时阈值 | `RobotApplication`（构造参数） | 唯一配置项 |
| 全局可变状态 | **无** | 实例之间互不串扰（有测试验证） |

关键不变式：

- 迎宾**只**发生在 `ABSENT → PRESENT` 且非抑制时；其它一切情况不迎宾、不补发。
- 送客**只**发生在 `LEFT_PENDING --TICK(离开≥timeout)--> ABSENT` 且非抑制时；
  抑制期间该转移照样完成（状态归位），但效果被丢弃且不补发。

## 4. 领域规则小结（对应题目场景表）

```mermaid
stateDiagram-v2
    [*] --> ABSENT
    ABSENT --> PRESENT: PERSON_ENTERED（非抑制 → 迎宾）
    PRESENT --> PRESENT: PERSON_ENTERED（重复，忽略）
    PRESENT --> LEFT_PENDING: PERSON_LEFT（记录 left_at）
    LEFT_PENDING --> PRESENT: PERSON_ENTERED（<timeout 返回，不迎宾不送客）
    LEFT_PENDING --> ABSENT: TICK 且离开≥timeout（非抑制 → 送客一次）
    ABSENT --> [*]
```

## 5. 未来扩展：避免长成一个大类

### 5.1 VIP 个性化迎宾

在 `policy.py` 前加一个 `PersonProfileService`（人员画像端口）：

```mermaid
flowchart LR
    APP[RobotApplication] --> PROF[PersonProfileService<br/>（新，端口/接口）]
    APP --> POL2[GreetingPolicy<br/>按画像选择话术]
```

- `RobotApplication` 在决定迎宾时向画像服务查询 `is_vip`，把结果作为参数传给 policy；
- policy 变成按画像分派的纯函数族（`greet(profile)` / `farewell(profile)`）；
- 状态机、抑制窗口**零改动**。

### 5.2 RAG 问答

对话期间的行为属于"会话域"，与迎宾域正交：

- 新增 `conversation.py`（或独立的 SessionManager 模块）拥有会话状态，
  监听 `CONVERSATION_*` 事件；
- RAG 检索器实现 `Retriever` 端口（接口），业务侧只依赖接口，
  底层可换 BGE + Chroma / 其它；
- 通过**事件总线**（在 Application 内用一个简单的分发列表即可）把同一事件
  广播给多个领域模块，各自维护自己的状态、各自返回各自的 Effect——
  `RobotApplication` 仍然只是编排者，不会膨胀。

### 5.3 ROS 2 导航 / 真实动作执行

Effect 是"意图"，不是指令。执行属于适配层：

```mermaid
flowchart LR
    APP[RobotApplication] -->|list of Effect| BUS[EffectBus（可后加）]
    BUS --> BRIDGE[robot_bridge<br/>ROS 2 适配器]
    BRIDGE -->|action goal| ROS[ROS 2 action server]
    BRIDGE -->|语音| TTS[TTS 服务]
```

- `robot_bridge` 是独立进程/包，把 `ROBOT_ACTION → action goal`、`SPEECH → TTS`
  翻译到 ROS 2，并把执行结果（完成/失败）回写为新的输入事件（如
  `ACTION_SUCCEEDED`），形成闭环；
- 业务核心（本仓库）保持纯 Python、可单测、无 ROS 依赖——正是题目
  ROS 2 判断题中"app 层与 bridge 层职责分离"的体现；
- 若需要机器人状态（如 `STAND` 模式）参与决策，把它建模成输入事件
  （`MODE_CHANGED`），由 `InteractionGate` 之类的门控消费，而不是让业务
  直接调用 ROS service。

### 5.4 防膨胀原则

1. 新需求先问"这是谁的状态"——状态放进对应领域模块，Application 只编排；
2. 判定（何时）与表达（说什么/做什么动作）分离：判定在 Application，
   表达在 policy；
3. 一切外部世界（ROS、相机、LLM）都从"事件输入 / Effect 输出"两个端口
   之外进入，核心永不 import 它们。

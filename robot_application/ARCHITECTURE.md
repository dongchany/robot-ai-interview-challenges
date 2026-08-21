# ARCHITECTURE.md — 机器人迎宾应用架构说明

## 1. 模块图与依赖方向

```mermaid
flowchart LR
    subgraph Sources["事件源（感知 / 系统）"]
        S1["PERSON_ENTERED / PERSON_LEFT"]
        S2["CONVERSATION_* / MEETING_*"]
        S3["TICK"]
    end

    App["application.py<br/>RobotApplication<br/>持有状态 · 转发事件 · 返回 Effect"]
    Rules["rules.py<br/>纯业务规则<br/>event + state -> effects + new_state"]
    State["state.py<br/>RobotState（冻结）<br/>在场 / 对话 / 会议 / 计时 / 去重"]
    Models["models.py<br/>Event / Effect 契约"]
    Out["Effect 列表<br/>wave_hand / welcome_guest / say_goodbye"]

    S1 & S2 & S3 --> App
    App --> Rules
    Rules --> State
    App --> Models
    Rules --> Models
    App --> Out
```

依赖方向（只允许自上而下）：

- `models.py`：无依赖，仅标准库。
- `state.py`：无包内依赖，仅标准库。
- `rules.py`：依赖 `models`、`state`。
- `application.py`：依赖 `models`、`rules`、`state`。

## 2. 各模块负责什么、不负责什么

| 模块 | 负责 | 不负责 |
|---|---|---|
| `models.py` | 定义 `Event` / `Effect` 冻结数据契约（公共接口） | 任何业务逻辑 |
| `state.py` | 定义内部状态 `RobotState`（冻结）与副本构造 | 事件处理、规则判断 |
| `rules.py` | 纯函数转换：事件 → `(effects, new_state)`，实现全部业务规则 | I/O、状态存储、硬件访问 |
| `application.py` | 持有唯一状态实例、转发事件、对外提供 `handle_event` / `snapshot` | 业务判断、外部副作用 |

关键边界：`application.py` 很薄，所有规则集中在 `rules.py`；`rules.py` 是纯函数模块，
不读写任何外部资源，因此可以脱离 ROS2 / 相机 / 硬件独立单元测试。

## 3. 状态归属

所有状态由**单个 `RobotApplication` 实例**独占持有（`self._state: RobotState`），
不存在全局变量，也不存在"隐藏状态"。`snapshot()` 返回冻结状态的独立副本，
外部无法修改内部状态。

| 需要管理的状态 | 字段 | 更新时机 |
|---|---|---|
| 当前是否有人 | `person_present` / `person_id` | `PERSON_ENTERED` / `PERSON_LEFT` |
| 是否正在对话 | `conversation_active` | `CONVERSATION_STARTED` / `CONVERSATION_ENDED` |
| 是否正在会议 | `meeting_active` | `MEETING_STARTED` / `MEETING_ENDED` |
| 最近离开时间 | `last_left_at` | `PERSON_LEFT` |
| 迎宾去重 | `welcomed` | 每次进入接待流程时 |
| 送客去重 | `goodbye_sent` | 计时满（`TICK`）时 |

派生属性（`busy`、`pending_departure`）实时计算、不落库，避免与基础字段失步。

## 4. 为什么不用直接依赖 ROS2

1. **本题核心是纯状态机业务逻辑**：不涉及通信、生命周期、节点图，直接依赖 ROS2 只会引入与本任务无关的复杂度。
2. **可测试性**：若 `handle_event` 内部直接调用 ROS2 API，单元测试就必须启动 ROS 环境（DDS、节点发现），无法做到当前这样"毫秒级、零外部依赖"的确定性测试。
3. **边界清晰**：本应用产出的是**意图/命令（Effect）**，例如 `wave_hand`。具体由谁执行（ROS2 action server、机械臂、TTS）是**执行层**的职责，不属于业务核心。
4. **题目明确要求**：业务模块不直接依赖 ROS2、相机或硬件 SDK。

因此核心包保持"零第三方依赖 + 纯 Python"，ROS2 作为未来的外层适配（见第 5 节）。

## 5. 未来如何扩展

扩展原则：**事件注册表 + Effect 契约 + 独立模块边界**，避免形成一个大而全的类。
`rules.py` 内部用 `{event_type: handler}` 注册表分发，新增事件类型只需新增一个纯函数并注册一行。

| 扩展方向 | 做法 | 核心包改动 |
|---|---|---|
| ROS2 节点 | 新增 `robot_bridge` / `ros2_node` 模块：订阅感知话题生成 `Event`，调用 `handle_event`，把 `Effect` 翻译为 ROS2 action goal（如 `/basic_action_play_v2`） | 零改动 |
| 导航模块 | 新增 `navigator` 独立模块与 `NAV_*` 事件、`move_to` 类 Effect | 仅注册新事件 |
| 语音模块 | `SPEECH` 类 Effect（`welcome_guest` / `say_goodbye`）交给独立 TTS 组件 | 零改动 |
| LLM 模块 | 对话管理独立为 `dialogue` 模块，接收 `CONVERSATION_*` 事件与用户文本，把回复作为新的 Effect；本应用只负责"何时允许机器人动作" | 仅注册新事件 |
| RAG 知识库 | 作为 LLM 模块的检索数据层，对本包透明 | 零改动 |
| VIP 支持 | 新增 `VIP_ENTERED` 事件与更高优先级规则函数 | 仅注册新事件 |

## 6. 数据流

```
Event ──> RobotApplication.handle_event(event)
            └─> rules.apply_event(event, state, timeout)
                  └─> (new_state, effects)
        状态更新为新状态；返回本次新产生的 effects（不补发历史）
RobotApplication.snapshot() ──> 冻结状态副本（外部不可修改）
```

不变式：

- 输入状态永不被修改（纯函数返回新状态）。
- 同一事件序列的结果完全确定，无随机、无外部依赖。
- `handle_event` 只返回**本次事件新产生**的效果，无副作用。

## 7. 关键设计决策记录

| 决策 | 理由 |
|---|---|
| 10 秒边界用 `>=` | 验收表 t=5 离开、t=15 TICK 触发送客 |
| 对话/会议抑制的动作永久丢弃（不补发） | 题目"结束后也不补发" |
| 计时在对话/会议期间持续运行，仅发送时刻判断抑制 | 保证语义一致、实现简单 |
| 单访客模型 | 题目为单接待流程，多访客并发不在范围内 |
| 未知事件防御性忽略 | 机器人系统不应因未知事件崩溃 |
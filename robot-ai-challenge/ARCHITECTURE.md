# 架构说明（ARCHITECTURE）

## 1. 模块图与依赖方向

```mermaid
flowchart LR
    subgraph 外部
        EV["事件源<br/>(相机/定时器/业务系统)"]
    end

    EV -->|Event| APP["application.py<br/>RobotApplication"]
    APP --> MOD["models.py<br/>Event / Effect"]
    APP --> ACT["activities.py<br/>ActivityState"]
    APP --> SES["sessions.py<br/>PersonSession"]
```

依赖方向（严格单向，无环）：

- `application.py` → `models.py`、`activities.py`、`sessions.py`
- `activities.py`、`sessions.py` → `models.py`（类型引用，可选）
- 任何业务模块都不依赖 ROS2 / 相机 / 硬件 SDK

## 2. 各模块负责什么、不负责什么

| 模块 | 负责 | 不负责 |
|------|------|--------|
| `models.py` | 定义 `Event` / `Effect` 数据契约 | 任何业务逻辑 |
| `activities.py` | 维护对话/会议"是否进行中"的活动开关 | 迎宾、送客、计时、人物状态 |
| `sessions.py` | 保存单个人物的接待周期状态（在场、已迎宾、离场时间、已送客） | 事件解析、效果生成、活动判定 |
| `application.py` | 事件入口与分发；计时判定（TICK 与离场时间差）；效果生成；快照 | 具体硬件动作执行；外部 SDK 调用 |

## 3. 状态归属

| 状态 | 归属 | 说明 |
|------|------|------|
| 人（present / welcomed / leave_ts / farewell_sent） | `sessions.PersonSession` | 一个 person 一个 Session；送客后重建 |
| 对话 / 会议（conversation_active / meeting_active） | `activities.ActivityState` | 任一激活即"忙碌" |
| 计时（absence_timeout_s、TICK 判定） | `application.RobotApplication` | 超时值可注入；TICK 只在 application 处理 |
| 去重 | Session 上的 `welcomed` / `farewell_sent` | 一次在场只迎一次、一次离场只送一次 |

**无全局可变状态**：全部状态挂在 `RobotApplication` 实例上；`snapshot()` 用 `deepcopy` 返回，外部修改不影响内部。

## 4. 未来扩展

### 4.1 增加 VIP 识别
- 新增 `features/vip.py`：输入 person_id → 输出 `is_vip: bool`。
- `application.py` 在生成迎宾效果时查一次 VIP，仅调整效果内容（如"尊贵的会员，欢迎光临"），不改变状态机。
- `sessions.py` 可增加 `is_vip` 缓存字段，避免重复查询。

### 4.2 增加 RAG（问答）
- 新增 `knowledge/rag.py`：提供 `answer(question) -> str`。
- 新增事件类型 `QUESTION_ASKED` 由 application 分发到 `knowledge/rag.py`，返回 `Effect("SPEECH", answer, ...)`。
- 与迎宾/送客状态机完全解耦，符合"单一职责 + 开闭原则"。

### 4.3 增加 ROS2 导航
- 新增 `adapters/robot_bridge.py`：实现 `RobotBridge` 接口（`execute(action) -> task_id`）。
- `application.py` 产生的 `Effect` 仍与 ROS2 无关；由外层适配器消费 `Effect` 并转发到 ROS2 action server。
- 测试仍可只测 application 层（mock RobotBridge），业务逻辑不受 ROS2 影响。

> 原则：`application` 只做"决策"（产生 Effect），硬件/外部系统通过**适配器**消费 Effect，避免形成一个大类。

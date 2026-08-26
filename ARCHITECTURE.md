# 架构设计

## 1. 模块图及依赖方向

```
┌─────────────────────────────────────────────────────┐
│                   外部事件源                          │
│  (传感器 / 对话服务 / 会议服务 / 定时器)               │
└──────────────────────┬──────────────────────────────┘
                       │ Event
                       ▼
┌─────────────────────────────────────────────────────┐
│            robot_application.application             │
│            RobotApplication (状态机)                  │
│  - 拥有全部运行时状态                                 │
│  - 事件路由 → 业务规则 → 生成 Effect                  │
└──────────┬───────────────────────┬──────────────────┘
           │ Effect                │ snapshot()
           ▼                       ▼
┌──────────────────┐    ┌──────────────────────┐
│  输出适配层       │    │  外部观察者 / 调试    │
│  (ROS 2 Bridge / │    │  (只读状态副本)       │
│   语音合成 /      │    └──────────────────────┘
│   硬件 SDK)       │
└──────────────────┘

依赖方向：外部 → application → models
           application 不依赖任何硬件 / ROS / 相机 SDK
```

`models.py` 位于最底层，只定义不可变数据类，不依赖任何其他模块。
`application.py` 依赖 `models.py`，包含全部业务逻辑和状态。

## 2. 各模块负责什么、不负责什么

### `robot_application/models.py`
- **负责**：定义 `Event` 和 `Effect` 两个公共数据类（frozen dataclass）。
- **不负责**：任何业务逻辑、状态管理、I/O。

### `robot_application/application.py`
- **负责**：
  - 维护迎宾状态机（人员在场、已迎宾、离场时间、已送客、对话/会议状态）。
  - 事件路由与业务规则判定。
  - 生成 `Effect` 列表（仅本次事件新产生的效果）。
  - 提供 `snapshot()` 返回防御性状态副本。
- **不负责**：
  - 硬件动作执行（挥手、移动）。
  - 语音合成与播放。
  - ROS 2 通信、相机图像、传感器驱动。
  - 事件的采集与时间戳生成。

### 输出适配层（未来扩展，当前未实现）
- **负责**：将 `Effect` 翻译为具体的 ROS 2 action / service 调用、语音 TTS 请求等。
- **不负责**：业务规则判定。

## 3. 状态归属

所有状态集中在 `RobotApplication._state`（`_State` dataclass）中：

| 状态字段 | 含义 | 谁修改 |
|---|---|---|
| `person_present` | 当前是否有人在场 | `PERSON_ENTERED` / `PERSON_LEFT` |
| `greeted` | 当前在场期间是否已迎宾（含被抑制的情况） | `PERSON_ENTERED` |
| `left_at` | 最近一次离场时间戳（离场确认窗口内） | `PERSON_LEFT` / `TICK` / `PERSON_ENTERED` |
| `farewelled` | 当前离场是否已送客 | `TICK` / `PERSON_ENTERED` |
| `conversation_active` | 对话是否进行中 | `CONVERSATION_STARTED` / `CONVERSATION_ENDED` |
| `meeting_active` | 会议是否进行中 | `MEETING_STARTED` / `MEETING_ENDED` |

`busy` 是计算属性，等于 `conversation_active or meeting_active`。

没有全局可变状态，每个 `RobotApplication` 实例独立拥有自己的状态。

## 4. 未来扩展策略

### 增加 VIP 识别
- 在 `Event` 中扩展 `person_id` 的语义，或新增 `VIP_IDENTIFIED` 事件类型。
- 在 `application.py` 中新增 `_vip_state` 子状态对象，由独立的 `_on_vip_identified` 处理器管理。
- 迎宾逻辑中增加分支：VIP 进入时输出专属欢迎语。
- **避免**将 VIP 逻辑直接堆进 `_on_person_entered`，应抽为 `_greet_vip()` 等小方法。

### 增加 RAG（知识库问答）
- 新增 `rag/` 子模块，封装向量检索与 LLM 调用。
- `application.py` 在 `CONVERSATION_STARTED` 后，将用户问题转发给 RAG 模块，RAG 返回答案作为 `Effect(SPEECH, ...)`。
- RAG 模块不持有人员在场状态，只接收查询文本，返回回答文本。
- 依赖方向：`application` → `rag`，`rag` 不反向依赖。

### 增加 ROS 2 导航
- 新增 `ros_bridge/` 子模块，作为输出适配层。
- `application.py` 产生 `Effect(ROBOT_ACTION, "navigate_to", value="lobby")`，由 `ros_bridge` 翻译为 ROS 2 action 调用。
- `application.py` 永远不 import `rclpy` 或任何 ROS 消息包。
- 可以通过依赖注入在 `RobotApplication.__init__` 中传入 `effect_sink` 回调，便于测试时替换为 mock。

### 避免形成大类
- 每新增一个能力域（VIP / RAG / 导航），新增独立子模块和独立状态对象。
- `RobotApplication` 只做事件路由和协调，不做具体实现。
- 状态按领域拆分（`_presence_state`、`_conversation_state`、`_vip_state`），通过组合而非继承扩展。

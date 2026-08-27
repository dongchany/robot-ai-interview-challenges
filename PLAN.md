# PLAN — 机器人 AI 应用工程师 · 第一轮

## 1. Problem Understanding

这是一个事件驱动的机器人迎宾应用。核心处理链路为：

```text
Event → State Transition → Effect Opportunity → Suppression Gate → Effect[]
```

应用只负责业务状态与 Effect 决策，不直接调用 ROS 2、相机或机器人硬件 SDK。`handle_event()` 每次只返回当前事件新产生的 Effect；conversation / meeting 期间产生的 Effect 直接丢弃，结束后不补发。

## 2. Core State

采用最小可变状态集：

| 状态 | 含义 |
|---|---|
| `reception_state`：`IDLE / PRESENT / LEFT_PENDING` | 接待生命周期主状态 |
| `left_at: float \| None` | 离场计时起点 |
| `conversation_active: bool` | 对话抑制开关 |
| `meeting_active: bool` | 会议抑制开关 |

不额外维护迎宾/送客去重 flag：

- 只有 `IDLE → PRESENT` 可以产生 welcome opportunity，因此同一 session 不会重复迎宾；
- 只有 `LEFT_PENDING → IDLE` 可以产生 farewell opportunity，因此同一次离场不会重复送客。

构造参数 `absence_timeout_s` 默认 10 秒，用作离场确认阈值。

## 3. Event Handling Plan

### `PERSON_ENTERED`

- `IDLE → PRESENT`：新接待周期，产生 `ROBOT_ACTION / wave_hand` 与 `SPEECH / 欢迎光临`；若当前处于 suppression，则两条 Effect 被丢弃，但状态仍进入 `PRESENT`。
- `PRESENT`：重复进入，无 Effect。
- `LEFT_PENDING → PRESENT`：在确认离场前返回，清除 `left_at`，仍是同一接待周期，不送客、不重新迎宾。

### `PERSON_LEFT`

- `PRESENT → LEFT_PENDING`，记录 `left_at = event.timestamp`。
- 本事件不立即送客。
- 在 `IDLE / LEFT_PENDING` 时无有效迁移。

### `TICK`

仅当：

```text
reception_state == LEFT_PENDING
AND event.timestamp - left_at >= absence_timeout_s
```

才执行 `LEFT_PENDING → IDLE` 并产生一次 farewell opportunity。否则无 Effect。

### `CONVERSATION_STARTED / ENDED`

只置位或复位 `conversation_active`，事件本身无 Effect，不补发过去被抑制的 Effect。

### `MEETING_STARTED / ENDED`

只置位或复位 `meeting_active`，规则同上。

## 4. Invariants

1. 只有 `IDLE → PRESENT` 可以产生迎宾，同一接待周期最多迎宾一次。
2. 只有 `LEFT_PENDING → IDLE` 可以产生送客，同一次确认离场最多送客一次。
3. 短暂离场后返回仍属于同一接待周期。
4. suppression 只影响 Effect delivery，不阻止业务状态迁移。
5. 被 suppression 丢弃的 Effect 不 queue、不 retry、不 replay。
6. `handle_event()` 只返回当前事件新产生的 Effect。
7. `snapshot()` 返回值被调用方修改后不能影响内部状态。
8. 无全局可变状态；业务模块不直接依赖 ROS 2、相机或硬件 SDK。

## 5. Testing Plan

使用 `pytest`，覆盖：

- 首次迎宾与重复进入；
- conversation / meeting 抑制及“不补发”；
- `PERSON_LEFT` 不立即送客；
- `< 10s` 与 `== 10s` 时间边界；
- farewell 只发生一次；
- 短暂离场后返回；
- 完整离场确认后重新进入；
- 官方完整时序；
- `snapshot()` 隔离；
- farewell 在 suppression 时被丢弃但 session 仍结束；
- 无 TICK 时即使经过 10 秒也不自动确认离场；
- 自定义 `absence_timeout_s`；
- conversation 与 meeting 重叠时两个 suppression flag 独立。

关键 expected values 直接按题目契约断言，不从实现常量导入，避免实现和测试共享同一错误答案。

## 6. Module Plan

| 模块 | 职责 | 不负责 |
|---|---|---|
| `robot_application/models.py` | `Event` / `Effect` 公共 frozen dataclass | 业务状态 |
| `robot_application/constants.py` | 内部协议字符串、状态标签、snapshot 键 | 可变状态、I/O |
| `robot_application/application.py` | 状态机与 `handle_event()` / `snapshot()` | ROS 2 / 硬件执行 |
| `tests/` | 公共接口黑盒契约测试 | 私有实现细节 |

未来真实动作执行应位于外围 adapter，例如：`Effect → ROS 2 Action Client / Speech / Navigation Adapter`。

## 7. Assumptions / Open Questions

1. **单一接待现场**：题目保留 `person_id`，但未定义多人并发规则，因此当前不实现 per-person 独立状态机。
2. **farewell Effect 编码**：题目只要求“送客一次”，未规定具体 `effect_type/value`；本实现采用 `SPEECH / 欢迎下次光临`。
3. **无 TICK 超时后返回**：离场确认由 `TICK` 驱动。若已经过 10 秒但期间没有 `TICK`，随后 `PERSON_ENTERED` 仍按 `LEFT_PENDING → PRESENT` 处理为同一 session。

## 8. 120-Minute Execution Plan

| 时段 | 工作 |
|---|---|
| 0–15 min | 读取题目、确定状态模型、提交 `PLAN.md`、创建 Draft PR |
| 15–40 min | 实现公共模型与核心状态机 |
| 40–70 min | 编写并运行自动化测试，优先覆盖官方时序和 10 秒边界 |
| 70–85 min | 完成 `ARCHITECTURE.md`，核对模块边界和状态归属 |
| 85–100 min | 完成 `REPORT.md` 与 ROS 2 判断题 |
| 100–108 min | 完成 `AI_USAGE.md` / `requirements.txt` |
| 108–116 min | 全量测试、接口契约检查、清理提交文件 |
| 116–120 min | 最终复核，将 PR 转为 Ready for review，截止后停止提交 |

## 9. Risks

| 风险 | 规避 |
|---|---|
| 10 秒边界写成 `> 10` | 使用 `elapsed >= timeout` 语义并测试恰好 10 秒 |
| 短暂返回与新 session 混淆 | 用 `LEFT_PENDING` 与 `IDLE` 区分 |
| suppression 错误阻断状态迁移 | 固定处理顺序：迁移 → opportunity → gate |
| conversation / meeting 重叠时提前解除抑制 | 分别维护两个独立 bool，并增加重叠测试 |
| snapshot 泄漏内部状态 | 每次返回新的仅含不可变值的 dict，并做行为测试 |

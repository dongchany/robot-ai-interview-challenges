# REPORT.md — 面试提交报告

## 1. 完成内容

- **核心包** `robot_application/`：`models.py`（Event / Effect 冻结数据契约）、
  `state.py`（RobotState 冻结状态）、`rules.py`（纯业务规则）、`application.py`（RobotApplication 门面）。
- **测试** `tests/`：20 个 pytest 用例，覆盖题目全部要求（含验收时间表端到端断言）。
- **文档**：`PLAN.md`、`ARCHITECTURE.md`、`REPORT.md`、`AI_USAGE.md`；`requirements.txt`。
- **环境**：Python 3.12.4、pytest 7.4.4；核心包零第三方依赖。

设计要点：

- 事件驱动纯状态机：`handle_event(event) -> list[Effect]`，只返回本次新产生的效果，无副作用、不依赖硬件。
- `snapshot()` 返回冻结状态副本，外部无法修改内部状态。
- 无全局变量、无隐藏状态；所有状态由 `RobotApplication` 实例独占持有。
- 事件处理采用"事件类型 → 纯函数"注册表，便于后续扩展而不膨胀主类。

## 2. 测试方法

测试命令（在项目根目录 `robot_application/` 下执行）：

```
python -m pytest tests -v
```

覆盖点对照：

| 题目要求 | 对应测试 |
|---|---|
| 首次迎宾与重复进入 | `test_first_entry_welcomes_guest`、`test_duplicate_entry_no_output`、`test_welcome_effect_structure` |
| 对话抑制（且结束后不补发） | `test_conversation_suppresses_welcome_and_never_resends`、`test_conversation_suppresses_goodbye_and_never_resends` |
| 会议抑制 | `test_meeting_suppresses_welcome_and_never_resends`、`test_goodbye_after_meeting_ends` |
| 离场 10 秒且只送客一次 | `test_goodbye_exactly_once_after_10_seconds`、`test_no_goodbye_before_10_seconds`、`test_tick_while_present_does_nothing` |
| 短暂离开后返回（不送客、不重复迎宾） | `test_short_return_no_goodbye_no_welcome` |
| 完整离场后再次进入 | `test_full_cycle_welcomes_again_after_goodbye` |
| 题目验收时间表（t=0..20） | `test_acceptance_table` |
| snapshot() 隔离 | `test_snapshot_is_frozen_and_detached`、`test_snapshot_reflects_current_state` |
| 公共接口 / 配置 / 防御性 | `test_public_import_paths`、`test_custom_absence_timeout`、`test_invalid_timeout_rejected`、`test_unknown_event_ignored`、`test_person_left_when_absent_ignored` |

## 3. 测试结果

```
============================= test session starts =============================
platform win32 -- Python 3.12.4, pytest-7.4.4, pluggy-1.0.0
collected 20 items

tests/test_application.py::test_first_entry_welcomes_guest PASSED        [  5%]
tests/test_application.py::test_welcome_effect_structure PASSED          [ 10%]
tests/test_application.py::test_duplicate_entry_no_output PASSED         [ 15%]
tests/test_application.py::test_conversation_suppresses_welcome_and_never_resends PASSED [ 20%]
tests/test_application.py::test_meeting_suppresses_welcome_and_never_resends PASSED [ 25%]
tests/test_application.py::test_conversation_suppresses_goodbye_and_never_resends PASSED [ 30%]
tests/test_application.py::test_goodbye_after_meeting_ends PASSED        [ 35%]
tests/test_application.py::test_goodbye_exactly_once_after_10_seconds PASSED [ 40%]
tests/test_application.py::test_no_goodbye_before_10_seconds PASSED      [ 45%]
tests/test_application.py::test_tick_while_present_does_nothing PASSED   [ 50%]
tests/test_application.py::test_short_return_no_goodbye_no_welcome PASSED [ 55%]
tests/test_application.py::test_full_cycle_welcomes_again_after_goodbye PASSED [ 60%]
tests/test_application.py::test_acceptance_table PASSED                  [ 65%]
tests/test_application.py::test_snapshot_is_frozen_and_detached PASSED   [ 70%]
tests/test_application.py::test_snapshot_reflects_current_state PASSED   [ 75%]
tests/test_application.py::test_public_import_paths PASSED               [ 80%]
tests/test_application.py::test_custom_absence_timeout PASSED            [ 85%]
tests/test_application.py::test_invalid_timeout_rejected PASSED          [ 90%]
tests/test_application.py::test_unknown_event_ignored PASSED             [ 95%]
tests/test_application.py::test_person_left_when_absent_ignored PASSED   [100%]

============================= 20 passed in 0.11s ==============================
```

**结论：20 个用例全部通过，0 失败、0 跳过。**

## 4. 未完成内容

- **未接入真实 ROS2 / 硬件**：按题目要求核心逻辑不依赖 ROS2、相机、硬件 SDK；本次交付为纯业务核心，未做真机/仿真联调。
- **未执行 Git / PR 提交流程**：本地环境无 Git 仓库。正式面试需 Fork 原仓库、创建 `candidate/<编号>` 分支、
  15 分钟内提交 PLAN.md 并创建 Draft PR，120 分钟内转 Ready for review（可后续补齐）。
- **单访客模型**：同一时间只服务一位访客（`person_id` 用于标识）；多访客并发不在本题范围内。
- **无日志 / 监控 / 状态持久化**：为保证核心纯净与可测试性，未引入。

## 5. 后续优化方向

1. 事件与参数校验（非法 `event_type`、非数值时间戳的明确错误处理）。
2. 多访客支持：按 `person_id` 维护独立在场会话与去重状态。
3. 时钟注入与真实时间驱动：由外部 TICK 改为内部定时器 + 时间源抽象，便于真实部署。
4. 硬件适配层：ROS2 action client（如 `/basic_action_play_v2`）、TTS、导航模块作为独立外层。
5. LLM 对话与 RAG 知识库：作为独立 `dialogue` 模块接入，仅通过事件/Effect 与本应用交互。
6. 状态持久化与监控告警，支持机器人重启后恢复接待流程。

## 6. ROS2 判断题

### 现场日志与命令输出

```
app          effect_created type=ROBOT_ACTION value=wave_hand
robot_bridge request_submitted task_id=task-17 action=wave_hand
robot_bridge accepted_async task_id=task-17

$ ros2 action info /basic_action_play_v2
Action clients: 1
Action servers: 0

$ ros2 service call /get_robot_mode crb_ros_msg/srv/GetRobotMode "{}"
mode_name: STAND

$ systemctl is-active robot-action.service
inactive
```

### 回答（区分事实 / 推断 / 待验证）

**1. 已经能证明什么**

- 事实：`app` 层产生了 `wave_hand` 效果（`effect_created`），迎宾逻辑正确触发。
- 事实：`robot_bridge` 收到并提交了任务（`request_submitted task_id=task-17`），应用 → 桥接层链路工作。
- 事实：日志记录了 `accepted_async`，说明目标曾被动作服务器接受（握手成功）。
- 事实（检查时刻）：`/basic_action_play_v2` 有 1 个 action client、**0 个 action server**。
- 事实：机器人当前模式为 `STAND`。
- 事实：`robot-action.service` 状态为 `inactive`。
- 推断：请求已经进入 ROS2 层，故障点不在迎宾业务逻辑，而在下游执行侧。

**2. accepted_async 是否代表机器人已经完成挥手**

- **不代表完成挥手**。`accepted_async` 只表示 action goal 被 server"接受"（ROS2 动作协议的握手确认），
  既不代表开始执行，更不代表执行完成。挥手是否真正完成，需要查看该 goal 的
  feedback / result（如 task-17 最终为 SUCCEEDED / ABORTED）。
- 推断：日志中没有 result 记录，因此"完成挥手"目前**无法证明**。
- 待验证：抓取 task-17 的 goal result，或重新触发后观察完整 goal → feedback → result 链路。

**3. 问题最可能在哪一层**

- 最可能在**执行层（部署/运行时层）**：`robot-action.service` 处于 `inactive`，
  且 `/basic_action_play_v2` 检查时刻没有在线 action server（`Action servers: 0`），
  说明没有执行进程在真正运行动作。上游（app → bridge → action 请求）日志正常，
  因此问题大概率不是迎宾逻辑，而是"动作执行服务未启动 / 未注册"。

**4. 下一步按什么顺序检查**

1. 检查并启动动作执行服务：`systemctl status robot-action.service` → `journalctl -u robot-action.service` 查日志 → `systemctl start robot-action.service`（必要时 enable 开机自启）。
2. 确认 action server 已注册：`ros2 action list`、`ros2 action info /basic_action_play_v2` 应显示 `Action servers: 1`。
3. 重新触发 `wave_hand`，观察 goal → feedback → result 完整链路，确认挥手完成。
4. 若仍未执行：检查机器人模式（`STAND` 可能需切换为允许动作的模式）、DDS 网络发现（`ros2 node list`、`ros2 daemon status`）、bridge 任务映射（task_id ↔ action 对应关系）。
5. 在仿真或真机上验证实际挥手效果。

**5. 当前能否直接执行真实动作，为什么**

- **不能**。理由（事实层面）：
  1. `robot-action.service` 处于 `inactive`，即动作执行服务没有运行；
  2. `/basic_action_play_v2` 检查时刻 `Action servers: 0`，没有可用的 action server；
  3. 即使目标曾被接受（`accepted_async`），在没有执行进程的情况下也不会真正执行；
  4. 机器人当前模式 `STAND`，是否允许执行挥手动作属于**待验证**项。
- 结论：必须先恢复执行服务、确认 action server 在线，并在合适模式下验证，才能执行真实动作。
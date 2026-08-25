# REPORT — 完成情况与 ROS 2 判断题

## 完成情况

### 已完成
- [x] `robot_application/models.py`：`Event`、`Effect` frozen dataclass，公共导入路径符合要求。
- [x] `robot_application/application.py`：`RobotApplication` 状态机，支持 7 种事件，`handle_event` 仅返回本次新产生的效果，`snapshot` 返回深拷贝。
- [x] `tests/test_application.py`：21 个测试用例，覆盖全部要求场景。
- [x] `ARCHITECTURE.md`：模块图、职责边界、状态归属、扩展策略。
- [x] `PLAN.md`：执行计划。
- [x] `AI_USAGE.md`：AI 使用说明。
- [x] `requirements.txt`：依赖声明。

### 未完成项
无。所有功能、测试和文档均已完成。

## 测试命令与结果

```bash
python -m pytest tests/ -v
```

结果：
```
============================= test session starts =============================
platform win32 -- Python 3.13.13, pytest-9.1.1, pluggy-1.6.0
collected 21 items

tests/test_application.py::TestFirstGreeting::test_first_person_entered_produces_wave_and_welcome PASSED
tests/test_application.py::TestFirstGreeting::test_repeated_entry_within_same_session_produces_nothing PASSED
tests/test_application.py::TestFirstGreeting::test_each_effect_has_a_reason PASSED
tests/test_application.py::TestBusySuppression::test_person_entered_during_conversation_is_suppressed PASSED
tests/test_application.py::TestBusySuppression::test_no_greeting_after_conversation_ends PASSED
tests/test_application.py::TestBusySuppression::test_person_entered_during_meeting_is_suppressed PASSED
tests/test_application.py::TestBusySuppression::test_farewell_suppressed_during_conversation PASSED
tests/test_application.py::TestBusySuppression::test_farewell_emitted_after_conversation_ends_via_tick PASSED
tests/test_application.py::TestAbsenceTimeout::test_no_farewell_before_timeout PASSED
tests/test_application.py::TestAbsenceTimeout::test_farewell_at_exactly_timeout PASSED
tests/test_application.py::TestAbsenceTimeout::test_farewell_only_once PASSED
tests/test_application.py::TestAbsenceTimeout::test_custom_timeout PASSED
tests/test_application.py::TestBriefAbsenceReturn::test_return_within_timeout_no_farewell_no_greeting PASSED
tests/test_application.py::TestBriefAbsenceReturn::test_return_after_timeout_starts_new_session PASSED
tests/test_application.py::TestSpecScenario::test_full_spec_table PASSED
tests/test_application.py::TestSnapshotIsolation::test_snapshot_returns_current_state PASSED
tests/test_application.py::TestSnapshotIsolation::test_mutating_snapshot_does_not_affect_internal_state PASSED
tests/test_application.py::TestSnapshotIsolation::test_snapshot_independent_calls PASSED
tests/test_application.py::TestEdgeCases::test_unknown_event_type_returns_empty PASSED
tests/test_application.py::TestEdgeCases::test_person_left_when_nobody_present PASSED
tests/test_application.py::TestEdgeCases::test_tick_when_person_present PASSED

============================= 21 passed in 0.24s ==============================
```

## ROS 2 判断题

### 给定信息回顾
```
app effect_created type=ROBOT_ACTION value=wave_hand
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

### 1. 已经能证明什么？

**事实（可直接从日志和命令输出确认）：**
- 应用层正确生成了 `wave_hand` 动作效果（`effect_created`）。
- `robot_bridge` 收到了动作请求并提交（`request_submitted`，task_id=task-17）。
- `robot_bridge` 接受了该异步任务（`accepted_async`），说明请求已进入 bridge 的任务队列。
- ROS 2 中存在 1 个 action client（即 robot_bridge），但 **0 个 action server**——没有节点在提供 `/basic_action_play_v2` 动作服务。
- 机器人当前模式为 `STAND`（站立状态，通常允许执行上半身动作）。
- `robot-action.service` 系统服务处于 `inactive`（未运行）状态。

### 2. `accepted_async` 是否代表机器人已经完成挥手？

**不代表。**

`accepted_async` 仅表示 `robot_bridge` 已接受任务并将其放入异步执行队列，是任务生命周期的**开始**而非结束。动作是否完成需要等待：
- ROS 2 action 的 `result` 回调返回成功状态；
- 或 `feedback` 显示进度达到 100%。

当前没有任何 `action_completed` / `result` 日志，且 action server 为 0，因此挥手动作**未被执行**。

### 3. 问题最可能在哪一层？

**最可能在硬件驱动 / ROS 2 节点层。**

因果链：
1. `robot-action.service` 未运行（inactive）→
2. 该服务通常负责启动 ROS 2 action server 节点 →
3. `ros2 action info` 显示 servers=0 →
4. robot_bridge 作为 client 提交了请求，但没有 server 接收和执行 →
5. 动作停留在 `accepted_async` 状态，永远不会完成。

应用层和 bridge 层工作正常（effect_created → request_submitted → accepted_async 链路完整），故障点在下游的动作执行服务。

### 4. 下一步按什么顺序检查？

按从底层到上层的顺序：

1. **启动 robot-action.service**
   ```bash
   sudo systemctl start robot-action.service
   sudo systemctl status robot-action.service
   ```
   确认服务是否能正常启动，若失败查看日志：
   ```bash
   journalctl -u robot-action.service --no-pager -n 50
   ```

2. **确认 action server 出现**
   ```bash
   ros2 action info /basic_action_play_v2
   ```
   预期 `Action servers: 1`。如果仍为 0，说明服务启动了但节点未正确注册 action，需检查节点日志。

3. **确认机器人模式允许动作执行**
   当前模式为 `STAND`，通常挥手动作在此模式下可执行。若动作仍失败，检查是否有模式互锁（如需要切换到特定动作模式）。

4. **重新提交动作并观察完整生命周期**
   触发一次 wave_hand，观察是否出现 `feedback` 和 `result` / `action_completed` 日志。

5. **若仍失败，检查 ROS 2 中间件连通性**
   `ros2 node list`、`ros2 topic list` 确认 DDS 通信正常。

### 5. 当前能否直接执行真实动作，为什么？

**不能。**

原因：
- `robot-action.service` 处于 `inactive`，ROS 2 action server 数量为 0。
- 没有 action server 意味着 `/basic_action_play_v2` 动作无人处理，client 提交的请求会无限期等待或超时。
- 直接执行真实动作会导致请求挂起，无法到达机器人硬件。
- **必须先启动 `robot-action.service`，确认 action server 可用后，才能安全地执行真实动作。**

### 事实 / 推断 / 待验证 区分

| 类别 | 内容 |
|---|---|
| **事实** | effect_created、request_submitted、accepted_async 日志存在；action clients=1, servers=0；mode=STAND；service=inactive |
| **推断** | 动作未执行；根因是 service inactive 导致无 action server；accepted_async 不代表完成 |
| **待验证** | 启动 service 后 action server 是否出现；动作是否能正常执行完成；服务启动失败的具体原因 |

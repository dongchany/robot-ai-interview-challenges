# REPORT.md

## 1. 完成情况

- [x] `robot_application/`：`models.py`、`state.py`、`application.py`、`__init__.py`，公共接口与题目完全一致；
- [x] `tests/`：pytest 用例 14 个，覆盖题目要求的 6 项 + 示例时序表 + 接口健壮性；
- [x] `ARCHITECTURE.md`：模块图、职责边界、状态归属、扩展路径；
- [x] `PLAN.md`：开题计划（15 分钟内提交，Draft PR 已创建）；
- [x] `AI_USAGE.md`：AI 使用说明；
- [x] `requirements.txt`：`pytest>=7.0`。

## 2. 测试命令与结果

环境：Python 3.11.6（满足 Python 3.10+），pytest 9.1.1。

```bash
python -m pytest tests -v
```

结果（14 passed）：

```
============================= test session starts =============================
platform win32 -- Python 3.11.6, pytest-9.1.1, pluggy-1.6.0
collected 14 items

tests/test_application.py::test_first_entry_greets PASSED                [  7%]
tests/test_application.py::test_repeat_entry_same_visit_does_not_greet_again PASSED [ 14%]
tests/test_application.py::test_conversation_suppresses_greeting_and_no_backfill PASSED [ 21%]
tests/test_application.py::test_conversation_suppresses_farewell_and_no_backfill PASSED [ 28%]
tests/test_application.py::test_meeting_suppresses_greeting PASSED      [ 35%]
tests/test_application.py::test_tick_during_conversation_no_farewell_and_no_backfill PASSED [ 42%]
tests/test_application.py::test_farewell_after_10s_only_once PASSED     [ 50%]
tests/test_application.py::test_short_absence_return_no_farewell_no_greet PASSED [ 57%]
tests/test_application.py::test_full_absence_then_reentry_is_new_visit PASSED [ 64%]
tests/test_application.py::test_snapshot_isolation PASSED               [ 71%]
tests/test_application.py::test_example_scenario PASSED                 [ 78%]
tests/test_application.py::test_handle_event_returns_only_new_effects PASSED [ 85%]
tests/test_application.py::test_unknown_event_ignored PASSED            [ 92%]
tests/test_application.py::test_custom_absence_timeout PASSED           [100%]

============================= 14 passed in 0.05s ==============================
```

题目“必须满足”示例时序逐条核对（`test_example_scenario` 已固化）：

| 时间 | 事件 | 期望输出 | 实际输出 | 结果 |
| ---- | ---- | -------- | -------- | ---- |
| 0 | PERSON_ENTERED | 挥手 + 欢迎光临 | wave_hand + “欢迎光临” | 通过 |
| 1 | PERSON_ENTERED | 无 | 空列表 | 通过 |
| 2 | CONVERSATION_STARTED | 无 | 空列表 | 通过 |
| 3 | PERSON_ENTERED | 无 | 空列表 | 通过 |
| 4 | CONVERSATION_ENDED | 无 | 空列表 | 通过 |
| 5 | PERSON_LEFT | 无 | 空列表 | 通过 |
| 14 | TICK | 无 | 空列表（9 秒未满） | 通过 |
| 15 | TICK | 送客一次 | wave_hand + “欢迎再来” | 通过 |
| 16 | TICK | 无 | 空列表（已确认离场） | 通过 |
| 20 | PERSON_ENTERED | 挥手 + 欢迎光临 | wave_hand + “欢迎光临” | 通过 |

## 3. 效果契约（自定义约定）

- 迎宾：`Effect("ROBOT_ACTION", "wave_hand", ...)` + `Effect("SPEECH", "欢迎光临", ...)`
- 送客：`Effect("ROBOT_ACTION", "wave_hand", ...)` + `Effect("SPEECH", "欢迎再来", ...)`
- 常量化于 `application.py` 顶部，供桥接层 / 测试稳定引用。

## 4. 未完成项 / 已知取舍

- **未完成**：无功能性缺口。以下为后续迭代项（不影响本轮评分）：
  - 并发/线程安全：当前假定事件按时间序单线程到达；若引入异步队列需加锁。
  - 多人员同时在场时按 `person_id` 独立跟踪，已支持但未做 UI 级可视化演示。
  - 未接入真实 ROS 2 / 相机 / TTS（本轮明确要求业务层不依赖硬件）。

## 5. ROS 2 判断题

### 5.1 证据（事实，来自给定输出）

| # | 输出 | 事实 |
| - | ---- | ---- |
| 1 | `app effect_created type=ROBOT_ACTION value=wave_hand` | app 层成功创建了“挥手”动作效果 |
| 2 | `robot_bridge request_submitted task_id=task-17 action=wave_hand` | bridge 向 ROS 2 action 提交了请求 task-17 |
| 3 | `robot_bridge accepted_async task_id=task-17` | bridge 收到“异步接受”信号 |
| 4 | `ros2 action info /basic_action_play_v2` → `Action clients: 1 / Action servers: 0` | 存在 1 个 action 客户端，但 **没有 action 服务端** 在提供该 action |
| 5 | `ros2 service call /get_robot_mode` → `mode_name: STAND` | 机器人当前模式为 STAND |
| 6 | `systemctl is-active robot-action.service` → `inactive` | 执行机器人动作的 systemd 服务**未运行** |

### 5.2 已经能证明什么

- 应用层逻辑本身正常：效果已生成、bridge 已发出请求；
- **存在一个明显的服务端缺失**：`/basic_action_play_v2` 没有任何 Action server，且负责动作执行的 `robot-action.service` 未激活（两者相互印证）；
- 机器人在事件发生时处于 STAND 模式（对判断“为何没动”提供背景，但 STAND 是否禁止动作**尚未验证**）。

### 5.3 `accepted_async` 是否代表机器人已经完成挥手？

**否。**

- `accepted_async` 只表示“请求在中间件/客户端层面被异步接收”，是“已受理”信号；
- 它**不代表** action server 已开始执行，更**不代表**挥手动作已实际完成；
- 真正的完成信号应来自 action 的 `goal done / result`（成功/失败/取消），或机器人本体的状态反馈。
- 在当前证据下，甚至不存在 action server（`Action servers: 0`），因此 `accepted_async` 很可能只是 bridge 内部缓冲队列的确认，而非执行确认。

### 5.4 问题最可能在哪一层

**执行层（robot-action.service / Action server 缺失）。**

推理链：
1. 日志显示请求已提交、已被“异步接受” → 应用层与 bridge 的发布链路正常；
2. `Action servers: 0` + `robot-action.service` inactive → 没有真正执行动作的进程；
3. 没有执行者，机器人自然不会有动作，且不会在日志中报“崩溃”级别的错误。

推断：**根因是负责执行动作的服务未启动**（可能崩溃后未自恢复、未开机自启、或从未被拉起）。

### 5.5 下一步按什么顺序检查

1. **启动服务并确认**：`sudo systemctl start robot-action.service`，再 `systemctl is-active robot-action.service`（期望 `active`）；
2. **确认 action server 注册**：`ros2 action info /basic_action_play_v2`，期望 `Action servers: 1`；若仍为 0，检查节点是否加载、action 名称/命名空间是否一致；
3. **重放一次动作并观察完成回调**：重跑 app，检查是否出现 `goal done` / `result`（而非仅 `accepted_async`）；
4. **检查机器人模式**：确认 STAND 模式下是否允许该动作（必要时切换模式后重试）；
5. **检查域/配置一致性**：`echo $ROS_DOMAIN_ID`（bridge 与 action server 必须一致）、`ros2 node list` 是否看到动作执行节点；
6. **看服务日志定位崩溃原因**：`journalctl -u robot-action.service -f` / `-n 200 --no-pager`，确认启动失败原因（依赖缺失、权限、配置文件错误等）；
7. 若仍无动作：继续向上排查 bridge 的 action 调用参数（goal 字段）、以及底层运动控制链路。

### 5.6 当前能否直接执行真实动作？为什么？

**不能。**

- `robot-action.service` 处于 `inactive`，执行动作的进程不存在；
- `ros2 action info` 显示 `Action servers: 0`，没有任何进程接收并执行该 action；
- `accepted_async` 只是“受理”信号，不是“执行完成”信号。

在没有任何 action server 的情况下，即使请求被接受，也不会有真实动作被执行。必须先启动并确认服务端在线，再重试。

## 6. 提交说明

- 分支：`candidate/L11-yy`
- PR 状态：已完成 → Ready for review
- 提交内容：`robot_application/`、`tests/`、`ARCHITECTURE.md`、`PLAN.md`、`REPORT.md`、`AI_USAGE.md`、`requirements.txt`

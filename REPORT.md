# REPORT — 机器人 AI 应用工程师 · 第一轮

## Implementation Summary

实现了一个事件驱动的机器人迎宾应用：

- `models.py`：保留题目要求的 `Event` / `Effect` frozen dataclass 公共接口。
- `constants.py`：集中内部协议字符串和状态标签，不包含可变状态。
- `application.py`：实现 `RobotApplication` 三态 FSM：`IDLE / PRESENT / LEFT_PENDING`。
- interaction suppression 由 `conversation_active`、`meeting_active` 两个独立 flag 管理。
- welcome / farewell 幂等性由状态迁移本身保证，不额外维护 sent/consumed flag。
- suppression 只丢弃 Effect，不阻止业务状态推进，不 queue、不 replay。
- `snapshot()` 每次返回新的基础类型 dict，调用方修改不会污染内部状态。
- 核心业务层不依赖 ROS 2、相机或机器人硬件 SDK。

## Test Command

```bash
python -m pytest -q
```

## Test Result

最终提交前已实际执行完整测试（Python 3.13.5）：

```text
16 passed in 0.04s
```

测试覆盖官方 6 类最低要求、官方完整时序以及自定义 timeout、重叠 suppression 等边界场景。

## Assumptions / Limitations

1. **Single reception context**：保留 `person_id` 公共字段，但题目未定义多人并发规则，因此当前不实现 per-person 状态机。
2. **Farewell Effect encoding**：题目只要求“送客一次”，未指定具体 `effect_type/value`；本实现采用单条 `SPEECH / 欢迎下次光临`。
3. **TICK-driven departure confirmation**：如果人员离场超过 timeout 但期间没有 `TICK`，则系统没有执行 confirmed-departure transition；随后返回仍视为同一 reception session。

## Incomplete Items

核心实现、测试和要求文档均已完成。Fork、候选人分支、Draft PR、Ready for review 以及 120 分钟截止控制属于正式 GitHub 提交流程，需要在真实考试仓库中执行，本文不伪造其完成状态。

---

# ROS 2 判断题

## Facts — 给定证据能直接证明什么

- app 日志出现：`effect_created type=ROBOT_ACTION value=wave_hand`。这能证明**被观察到的这条事件路径已经走到应用层 Effect 创建**。
- bridge 日志出现：`request_submitted task_id=task-17 action=wave_hand`。
- bridge 日志出现：`accepted_async task_id=task-17`。
- 检查时 `/basic_action_play_v2` 显示 `Action clients: 1`、`Action servers: 0`。
- `/get_robot_mode` 返回 `mode_name: STAND`。
- 检查时 `robot-action.service` 返回 `inactive`。

这些证据不能单独证明整个业务状态机、ROS 2 action server 或物理机器人动作已经成功完成。

## `accepted_async` 是否代表机器人已经完成挥手

**不代表。**

`accepted_async` 的精确定义需要结合 bridge 实现确认。当前日志最多表明 bridge 内部某个异步提交流程到达了“accepted”状态；它不是物理动作完成证明，也不能替代 ROS 2 Action result / 机器人实际执行反馈。

## Most Likely Fault Domain — 推断

当前最强的故障假设是 **ROS 2 action execution path / Action Server 一侧**。

主要依据是检查时 `/basic_action_play_v2` 有 client、没有 server。没有被发现的 Action Server 时，客户端无法通过该 action endpoint 完成正常 goal 执行链路。`robot-action.service` 同时处于 inactive 进一步提高了“动作执行侧服务未正常提供”的可能性，但两者之间是否存在直接 provider 关系仍需验证。

这是一项 **strong hypothesis**，不是已经证明的 root cause。

## Unknown / Need Verification — 待验证项

1. `robot-action.service` 是否就是 `/basic_action_play_v2` 的 provider，或是否负责启动该 provider。
2. `robot-action.service` 在 `task-17` 请求发生时是否也处于 inactive；现有输出只反映检查时状态。
3. `accepted_async` 在 bridge 中具体表示入队成功、future 创建成功、goal submission，还是其他内部状态。
4. Action Server 是否因为进程启动失败、崩溃、lifecycle 状态不正确而未注册。
5. 是否存在 namespace / remapping 导致 client 与 server 使用了不同 action name。
6. DDS discovery / domain / network 是否影响 server 发现。
7. 硬件 controller 和机器人动作执行链路是否健康。

## Next Checks — 排查顺序

1. 明确 `/basic_action_play_v2` 的预期 provider node / service。
2. 查看 `systemctl status robot-action.service`，确认 inactive 的直接原因与最近状态。
3. 查看 `journalctl -u robot-action.service`，定位启动失败、退出或依赖错误。
4. 检查 `ros2 node list`、`ros2 action list`、`ros2 action info /basic_action_play_v2`，确认实际 graph。
5. 若 node 使用 lifecycle，检查 lifecycle state；同时核对 namespace / remapping / launch 参数。
6. provider 进程应存在但 graph 仍异常时，再排查 DDS domain、discovery 和网络。
7. ROS action 链路恢复后，再进入 hardware/controller 层验证。

## 当前是否可以直接执行真实动作

**不应把真实动作作为第一验证手段。**

当前 action server 未被发现，执行链路状态不明确。应优先使用 service status、journal、ROS graph、lifecycle 等只读检查建立证据；确认 provider、动作接口和现场安全条件后，再进行受控、最小风险的真实动作测试。

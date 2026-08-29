# REPORT —— 机器人迎宾应用（第一轮实战）

## 完成情况

- 实现 `robot_application/`（models / state / rules / application），公共接口与题目一致。
- 覆盖全部 6 条业务规则，并含题目示例表的回归测试。
- 测试覆盖题目要求的全部场景（见 `tests/test_application.py`）。
- 架构、计划、AI 使用说明均已提交。

## 测试命令与结果

```text
$ python -m pytest -q
..........                                                               [100%]
10 passed in 0.04s
```

覆盖场景：首次迎宾与重复进入、对话/会议抑制、离场 10 秒只送客一次、
短暂离开后返回、完整离场后再次进入、snapshot() 隔离、题目示例表回归。

## 未完成项

- 无。

## ROS 2 判断题答案

### 1. 已经能证明什么（事实）

- 应用层产出了 `ROBOT_ACTION value=wave_hand` 效果（`effect_created`）。
- `robot_bridge` 收到并提交了动作请求（`request_submitted task_id=task-17`）。
- `robot_bridge` 对该请求做了异步受理（`accepted_async task_id=task-17`）。
- 动作客户端 `/basic_action_play_v2` 存在（`Action clients: 1`）。
- 动作服务器数为 0（`Action servers: 0`）。
- `/get_robot_mode` 服务可达，返回 `mode_name: STAND`。
- `robot-action.service` 处于 `inactive` 状态。

### 2. `accepted_async` 是否代表机器人已完成挥手？

否。它只表示 bridge 层已受理该异步任务并给出确认（本地簿记），既不代表动作服务器
已接收，更不代表执行完成。实际 `Action servers: 0`，动作尚未被任何服务器接手。

### 3. 问题最可能在哪一层？

在动作服务器 / 机器人执行层。`Action servers: 0` 且 `robot-action.service inactive`
说明承载 `/basic_action_play_v2` 动作服务器的服务没有运行。

### 4. 下一步按什么顺序检查（推断 + 待验证）

1. `systemctl status robot-action.service` 与 `journalctl -u robot-action.service`
   —— 查为什么 inactive。
2. `sudo systemctl start robot-action.service`，再确认 `is-active` 为 active。
3. `ros2 action list` 与 `ros2 action info /basic_action_play_v2` —— 确认
   `Action servers: 1`。
4. `ros2 node list` —— 确认动作服务器节点在线。
5. `ros2 action send_goal /basic_action_play_v2 ...` —— 实际发一次目标验证执行。
6. 确认 `STAND` 模式下是否允许执行挥手动作。

### 5. 当前能否直接执行真实动作？为什么？

不能。动作服务器数为 0、`robot-action.service` 未运行，没有服务器能接受并执行目标，
因此真实动作无法执行；需先恢复动作服务器/服务。

## 事实 / 推断 / 待验证 区分

- **事实**：`accepted_async`、`Action servers: 0`、`inactive`、`STAND` 均为日志/命令直接输出。
- **推断**：动作服务器未运行 → 导致动作无人执行（由 `Action servers: 0` + `inactive` 推得）。
- **待验证**：启动服务后服务器是否出现、挥手动作是否与 `STAND` 模式兼容、硬件能否实际执行。

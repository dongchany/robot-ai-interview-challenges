# REPORT

## 完成情况

全部业务规则与真值表已实现，测试全绿。

- `robot_application/models.py` — 固定公共数据模型 `Event` / `Effect`
- `robot_application/engine.py` — 纯状态机 `State` + `reduce`
- `robot_application/application.py` — 公共门面 `RobotApplication`
- `tests/test_application.py` — 13 个测试覆盖全部要求场景
- 文档：`ARCHITECTURE.md` / `PLAN.md` / `REPORT.md` / `AI_USAGE.md` / `requirements.txt`

## 测试命令与结果

```text
$ python -m pytest tests/ -v
13 passed in 0.04s
```

覆盖场景：首次迎宾与重复进入、对话与会议抑制、离场 10 秒及只送客一次、短暂离开后返回、完整离场后再次进入、`snapshot()` 隔离、实例互不影响、无人在场时的事件为 no-op，以及题目给定的完整真值表。

## 未完成项

无。

## ROS 2 判断题

给定日志与命令输出：

```text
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

### 1. 已经能证明什么

**事实（Fact）**：应用层正确产出了挥手意图 `effect_created type=ROBOT_ACTION value=wave_hand`；`robot_bridge` 把该意图转成了 action 请求并提交（`request_submitted`）且被接受（`accepted_async`）。

**推断（Inference）**：从 app → robot_bridge → ROS 2 action client 的“意图→请求→接受”链路是通的。

### 2. `accepted_async` 是否代表机器人已经完成挥手

**否。** `accepted_async` 只表示 action 请求被 action server **接受**（accept），进入执行队列，尚未执行、更未完成。真正完成需要 action client 收到 result，且 goal handle 状态为 `succeeded`（`aborted` 则表示执行失败）。这是**事实层面的语义**，而非推断。

### 3. 问题最可能在哪一层

最可能在**动作执行服务层**。

- `ros2 action info /basic_action_play_v2` 显示 `Action servers: 0`，即当前**没有**任何 action server 提供 `/basic_action_play_v2`。
- `systemctl is-active robot-action.service` 返回 `inactive`，即执行动作的服务未运行。

两者相互印证：请求能被接受，但没有任何服务端在执行，故动作不会完成。

### 4. 下一步按什么顺序检查

1. `ros2 action list` 确认 `/basic_action_play_v2` 是否在列表中；`ros2 node list` 确认提供该 action 的节点是否存活（**待验证项**）。
2. 启动服务：`systemctl start robot-action.service`，再用 `systemctl status` 与 `ros2 action info` 确认 `Action servers >= 1`。
3. 确认 action server 与 client 的 action **类型**、**命名空间**一致（类型不匹配会无法建立连接）。
4. 手动触发验证端到端：`ros2 action send_goal /basic_action_play_v2 ...`，观察是否最终 `succeeded`；同时查 `robot_bridge` 是否收到 `task-17` 的 result。
5. 检查机器人模式：`get_robot_mode` 当前为 `STAND`，确认该模式下是否允许播放动作（可能需要在特定模式才放行）。

### 5. 当前能否直接执行真实动作，为什么

**不能。** 因为 `Action servers: 0`（没有 action server），且 `robot-action.service` 为 `inactive`。没有服务端，action 请求只能被接受而无人执行，真实动作无法完成。必须先启动执行动作的服务，使 action 具备 server 后，才能继续验证。

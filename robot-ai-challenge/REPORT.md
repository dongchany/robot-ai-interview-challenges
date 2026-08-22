# REPORT — 机器人迎宾应用（第一轮实战）

## 1. 完成情况

- ✅ 完整实现 `robot_application`（models / activities / sessions / application）
- ✅ 公共接口与题目一致：`Event` / `Effect`（frozen dataclass）、`RobotApplication(absence_timeout_s=10.0)`、`handle_event()`、`snapshot()`
- ✅ 6 条业务规则全部实现，并以测试固化
- ✅ 无全局可变状态；`snapshot()` 深拷贝隔离
- ✅ 业务模块不依赖 ROS2 / 相机 / 硬件 SDK
- ✅ 16 个 pytest 测试全部通过
- ✅ `ARCHITECTURE.md`、`PLAN.md`、`AI_USAGE.md`、`requirements.txt` 齐备

## 2. 测试命令与结果

```bash
python -m pytest tests/ -v
```

结果（Python 3.12.10 / pytest 9.1.1 / Windows）：

```
collected 16 items
tests/test_example_table.py ... PASSED
tests/test_farewell.py ........ 4 passed
tests/test_snapshot.py ........ 2 passed
tests/test_suppression.py ..... 5 passed
tests/test_welcome.py ......... 4 passed
============================= 16 passed in 0.08s ==============================
```

覆盖清单（对应题目要求）：

| 题目要求 | 对应测试 |
|---|---|
| 首次迎宾与重复进入 | `test_first_entrance_welcomes_once_and_only_once` |
| 对话和会议抑制 | `test_suppression.py`（5 例） |
| 离场 10 秒及只送客一次 | `test_farewell_after_exactly_timeout_and_only_once` 等 |
| 短暂离开后返回 | `test_short_absence_returns_without_farewell_or_second_welcome` |
| 完整离场后再次进入 | `test_entrance_after_complete_departure_starts_new_cycle` |
| `snapshot()` 隔离 | `test_snapshot.py`（2 例） |
| 题目示例事件表 | `test_example_event_table`（0~20 逐条断言） |

## 3. 未完成项 / 说明

- 无已知未完成项。
- 未集成真实 ROS2 环境与硬件（题目明确要求业务模块不依赖 SDK，因此应用层仅产生 `Effect`，动作由外层适配器执行）。

## 4. ROS 2 判断题

### 证据（日志原样）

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

### 判断

#### 1. 已经能证明什么

**事实：**
- 应用层已产生 `wave_hand` 效果（`effect_created`）—— 决策层工作正常。
- 适配层已把动作包装为 task 并发出请求（`request_submitted task_id=task-17`）。
- 适配层收到了动作服务器的异步确认（`accepted_async task_id=task-17`）—— 说明**发送通道**已通，task-17 已被接收（但未完成）。
- 当前 `/basic_action_play_v2` 上 **Action servers: 0**（只有 1 个 client，没有 server）。
- 机器人当前模式为 `STAND`（站立，非执行中/异常状态）。
- `robot-action.service` 处于 **inactive**。

**可以证明的结论：** 应用决策与请求已正确发出，问题不在应用/业务层。

#### 2. `accepted_async` 是否代表机器人已经完成挥手

**不是。** `accepted_async` 只表示动作服务器**已接受任务**（加入执行队列/回调已受理），**不代表动作完成**。挥手是否真的执行、是否完成，需要等待动作的 `result` / 反馈（feedback）/ 最终 result 状态。`accepted` 与 `succeeded` 是两个不同阶段。

#### 3. 问题最可能在哪一层

最可能在**执行层（robot-action 服务 / 动作服务器）**，理由（推断）：

- 决策层 ✅（effect_created）
- 请求/通信层 ✅（request_submitted + accepted_async，说明中间有 server 受理）
- 但 `ros2 action info` 显示 `/basic_action_play_v2` **没有 server**，且 `robot-action.service` **inactive** —— 高度怀疑承载动作服务器的进程/服务没有运行或已退出。
- 可能的歧义点：`accepted_async` 可能来自一个**不同的、仍在运行的 server**，或来自网关的本地受理；需要进一步验证是哪个节点/进程在响应。

#### 4. 下一步按什么顺序检查

按"从证据最硬 → 最软"的顺序：

1. `systemctl status robot-action.service` / 查看日志：服务为什么 inactive？启动失败还是未启动？→ 修复/启动服务。
2. 服务启动后重跑 `ros2 action info /basic_action_play_v2`：确认 **Action servers ≥ 1**。
3. 若 server 出现但挥手仍不执行：`ros2 action list -t` 确认类型；对比 task 里 action 名称与 server 是否匹配。
4. 用 `ros2 action send_goal` 直接对 `/basic_action_play_v2` 手动发一次 goal：验证 server 能否完成动作。
5. 若手动 goal 成功 → 问题在适配层 task 构造（名称/参数/namespace）；若失败 → 问题在 server 实现或硬件/驱动。
6. 检查 `mode_name: STAND` 与动作要求（某些动作要求先进入特定模式），必要时查 `get_robot_mode` / 模式切换服务。
7. 最后检查电机/驱动层硬件状态（刹车、急停、电池等）。

#### 5. 当前能否直接执行真实动作，为什么

**不能直接执行。** 理由：

- 事实：`robot-action.service` inactive；`ros2 action info` 显示 `/basic_action_play_v2` **Action servers: 0**。即当前没有可用的动作服务器来处理 `wave_hand`。
- `accepted_async` 不能当作"已执行"；在缺少 server 的情况下直接下发真实动作既无保障也有安全风险。
- 必须先在机器人侧把动作服务拉起来（service active + action server 上线）、手动 goal 验证通过、确认模式/安全条件后，才能放行真实动作。

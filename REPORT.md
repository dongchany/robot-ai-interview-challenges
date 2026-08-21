# 完成报告（REPORT）

## 完成情况

已实现：

- `robot_application/models.py`：`Event`、`Effect` 两个不可变数据模型，公共接口与题目一致；
- `robot_application/state.py`：`ReceptionState` 集中持有 6 项状态，`snapshot()` 返回隔离快照；
- `robot_application/application.py`：`RobotApplication` 实现 `handle_event()` / `snapshot()` 与六条业务规则；
- `tests/test_application.py`：覆盖题目要求的全部场景 + 核心时序集成测试。

已测试：首次迎宾、重复进入、对话抑制（含不补发）、会议抑制、离场不足/达到 10 秒、同一次离场只送一次、短暂离开后返回、完整离场后重新迎宾、snapshot 隔离、题目时序表。

未实现（题目明确要求不做的部分）：不依赖/不安装 ROS 2、相机、硬件 SDK，不实现真实机器人控制、相机识别、RAG、数据库、Web 服务。

## 测试命令

```bash
python -m pytest -q
```

## 测试结果

```
...........                                                              [100%]
11 passed in 0.44s
```

详细列表（`python -m pytest -v`）：

- `test_first_enter_greets` PASSED
- `test_repeat_enter_does_not_greet` PASSED
- `test_conversation_suppresses_greeting_and_no_backfill` PASSED
- `test_conversation_suppresses_farewell_and_no_backfill` PASSED
- `test_meeting_suppresses_actions` PASSED
- `test_absence_less_than_timeout_no_farewell` PASSED
- `test_absence_reaches_timeout_farewell_once` PASSED
- `test_short_absence_return_no_farewell_no_regreet` PASSED
- `test_full_absence_then_reenter_greets_again` PASSED
- `test_snapshot_isolation` PASSED
- `test_required_sequence` PASSED

## 未完成项

无。题目列出的必做项均已实现并通过测试；明确要求“不做”的部分（ROS 2/相机/硬件/RAG/数据库/Web）均未引入。

## ROS 2 判断题

### 1. 已经能证明什么

**事实**（日志直接给出）：

- 应用层 `app` 产生了一个 `ROBOT_ACTION` 效果，`value=wave_hand`（即“想挥手”的意图已产生）。
- `robot_bridge` 打印 `request_submitted`，说明意图已从应用层传到桥接层并提交成一个请求（`task-17`）。
- `robot_bridge` 打印 `accepted_async`，说明桥接层“异步受理”了该请求。
- `ros2 action info /basic_action_play_v2`：`Action clients: 1`、`Action servers: 0`。
- `ros2 service call /get_robot_mode` 返回 `mode_name: STAND`：该 ROS 2 服务可调用，机器人当前模式为 STAND。
- `systemctl is-active robot-action.service` 返回 `inactive`：该服务当前未处于 active 状态。

**推断**：

- `Action servers: 0` 意味着没有 action server 监听 `/basic_action_play_v2`，因此没有节点接手执行该动作。
- `accepted_async` 只表示桥接层受理，不表示 ROS 2 action 或硬件执行完成。
- `robot-action.service` 未运行与 `Action servers: 0` 高度相关，最可能是 `/basic_action_play_v2` action server 的提供进程；但二者对应关系仍需进一步验证，在确认前不能断定它就是 action server 的直接提供者。

**尚未验证**：

- 挥手是否真正由执行器/机械臂完成（无任何完成回调或反馈日志，且现有证据反而指向“未执行”）。
- `accepted_async` 之后桥接层是否出错/超时（日志里没有后续 callback 结果）。
- 硬件执行层本身的状态（无直接日志）。

### 2. `accepted_async` 是否代表机器人已经完成挥手

不能。`accepted_async` 只代表“请求已被异步受理/提交”，是链路中的中间步骤，不等于“动作真正执行完成”。结合 `Action servers: 0` 与 `robot-action.service inactive`，挥手大概率根本没有真正执行。必须把“请求提交/受理”和“动作执行完成”分开判断。

### 3. 问题最可能在哪一层

最可能在 **ROS 2 action 层 / 动作执行服务层**。现有证据只能证明：`app` 已产生 `ROBOT_ACTION`、`robot_bridge` 已 `request_submitted`、`robot_bridge` 已 `accepted_async`——即“意图 → 请求 → 受理”这一段发生了；但不能据此证明 bridge 之后的执行链路完全正常。`Action servers: 0` 说明 `/basic_action_play_v2` 目前没有 action server 接手执行；`robot-action.service` 为 `inactive`，与此高度相关、最可能是该 action server 的提供进程，但二者对应关系仍需进一步验证。因此问题最可能集中在“action server 未就绪”这一层，其下层的硬件执行也就无从到达。

### 4. 下一步按什么顺序检查

从应用层向下，但先落实执行侧：

1. **应用层**：复测 `app` 是否稳定产生 `wave_hand`（已有证据，可快速确认）。
2. **桥接层**：核对 `request_submitted` 的目标 action 名 `/basic_action_play_v2` 是否与服务端一致；查 `accepted_async` 之后是否有失败/超时回调。
3. **ROS 2 action 层**：`ros2 action info` 已显示 `servers: 0`，确认应由哪个节点/进程提供该 action server、为何未起来。
4. **服务/节点层**：先确认 `robot-action.service` 是否确实负责提供 `/basic_action_play_v2` action server（核对 unit 配置、启动脚本或日志）；确认后，再决定是否 `systemctl start robot-action.service`，并复查 action server 是否从 0 变为 1。
5. **硬件执行层**：服务与 action server 就绪后，再验证机械臂/执行器是否真的完成挥手（关节角、电机或传感器反馈）。

（`/get_robot_mode` 返回 `STAND` 只说明该服务本身可调用、当前模式为 STAND，不能证明动作执行链路正常；问题更具体地指向 action server 未就绪，而非 ROS 2 整体不可用。）

### 5. 当前能否直接执行真实动作

不能。虽然应用→桥接的链路已打通，且 `/get_robot_mode` 服务可用（返回 STAND），但：

- `Action servers: 0` —— 没有 action server 接受动作 goal；
- `robot-action.service inactive` —— 该服务进程未处于 active 状态（是否为 action server 提供者仍需验证）。

因此当前只能确认“挥手意图已产生并提交到桥接层”，无法执行真实挥手。必须先在服务/节点层确认并启动真正提供 `/basic_action_play_v2` action server 的进程（需先验证 `robot-action.service` 是否即为该提供者）、确认 action server 就绪且 action 名称/接口与桥接层匹配后，才具备执行真实动作的条件。

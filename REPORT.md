# REPORT.md — 完成报告

## 1. 完成情况

| 交付项 | 状态 | 说明 |
|--------|------|------|
| `robot_application/models.py` | ✅ | Event / Effect frozen dataclass，与题目要求一致 |
| `robot_application/application.py` | ✅ | RobotApplication：handle_event / snapshot / register_handler |
| `robot_application/state.py` | ✅ | ApplicationState 集中状态管理 |
| `robot_application/handlers/` | ✅ | presence / conversation / meeting / tick 四个处理器 + base 协议 |
| `tests/test_application.py` | ✅ | 8 个测试用例，覆盖全部要求维度 |
| `ARCHITECTURE.md` | ✅ | 模块图、职责边界、状态所有权、VIP/RAG/ROS 2 扩展方案 |
| `PLAN.md` | ✅ | 任务理解、架构决策、实施步骤、测试计划、风险应对 |
| `REPORT.md` | ✅ | 本文件 |
| `AI_USAGE.md` | ✅ | AI 使用说明 |
| `requirements.txt` | ✅ | 依赖声明 |
| `main.py` | ✅ | 演示入口（11 步场景 + 状态快照） |

### 未完成项

无。所有题目要求的功能、测试维度和文档均已完成。

---

## 2. 测试命令与结果

### 运行命令

```bash
# pytest（推荐）
python -m pytest tests/ -v

# unittest（同样支持，测试类继承 unittest.TestCase）
python -m unittest tests.test_application -v
```

### 测试结果（pytest，8 passed）

```
tests/test_application.py::TestRequiredScenario::test_full_scenario PASSED
tests/test_application.py::TestEdgeCases::test_custom_timeout PASSED
tests/test_application.py::TestEdgeCases::test_handle_event_returns_new_list PASSED
tests/test_application.py::TestEdgeCases::test_meeting_suppresses_greeting_and_farewell PASSED
tests/test_application.py::TestEdgeCases::test_person_id_preserved PASSED
tests/test_application.py::TestEdgeCases::test_return_within_timeout_no_farewell_no_regreet PASSED
tests/test_application.py::TestEdgeCases::test_snapshot_immutability PASSED
tests/test_application.py::TestEdgeCases::test_unknown_event_ignored PASSED

============================== 8 passed in 0.75s ==============================
```

### 测试覆盖维度对照

| 题目要求覆盖 | 对应用例 |
|-------------|---------|
| 首次迎宾与重复进入 | `test_full_scenario`（t=0 迎宾，t=1 重复进入无输出） |
| 对话和会议抑制 | `test_full_scenario`（t=2~4 对话）、`test_meeting_suppresses_greeting_and_farewell` |
| 离场 10 秒及只送客一次 | `test_full_scenario`（t=14 无、t=15 送客、t=16 无）、`test_custom_timeout` |
| 短暂离开后返回 | `test_return_within_timeout_no_farewell_no_regreet` |
| 完整离场后再次进入 | `test_full_scenario`（t=20 新接待迎宾） |
| snapshot() 隔离 | `test_snapshot_immutability`、`test_handle_event_returns_new_list` |

### 演示入口运行结果

```bash
python main.py
```

输出 11 步场景的逐步效果和最终状态快照，与题目预期完全一致（t=0 挥手+欢迎光临，t=15 送客，t=20 再次挥手+欢迎光临，其余均无输出）。

---

## 3. ROS 2 判断题答案

### 已知证据（事实）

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

---

### 问题 1：已经能证明什么？

**已证明的事实：**

1. **业务层（app）正常**：成功产生 `effect_created`，类型 `ROBOT_ACTION`，值 `wave_hand`。
2. **桥接层（robot_bridge）接收并提交了任务**：`request_submitted task_id=task-17 action=wave_hand`，说明 app → bridge 的调用链通了。
3. **robot_bridge 内部接受了异步任务**：`accepted_async task_id=task-17`，任务进入 bridge 的异步处理流程。
4. **机器人模式服务可用**：`/get_robot_mode` 服务正常响应，当前模式为 `STAND`。
5. **robot-action.service 未运行**：`systemctl is-active` 返回 `inactive`。
6. **`/basic_action_play_v2` 没有 action server**：`Action servers: 0`，仅有 1 个 client（即 robot_bridge 或其下游）。

**尚未证明的（推断，非事实）：**
- 机器人是否实际执行了挥手（无物理反馈、无 action result）。
- `accepted_async` 是来自 ROS 2 action server 的 goal accepted 还是 bridge 内部接受（鉴于 0 servers，更可能是后者）。

---

### 问题 2：`accepted_async` 是否代表机器人已经完成挥手？

**否。**

理由：

1. **语义层面**：`accepted_async` 仅表示任务被**接受**进入异步处理队列，不代表执行完成。在异步任务模型中，"接受"和"完成"是两个独立阶段，中间还有"执行中"。
2. **ROS 2 action 语义层面**：一个 ROS 2 action goal 的完整生命周期是 `accepted → executing → succeeded / aborted / canceled`。`accepted` 只是起点，`succeeded`（携带 result）才代表完成。当前没有任何 result 或 succeeded 证据。
3. **关键反证**：`/basic_action_play_v2` 的 `Action servers: 0`——没有任何 action server 在运行，根本不存在能执行该 action 并返回 result 的节点。因此 `accepted_async` 极有可能是 **robot_bridge 内部的任务接受**（在转发到 action server 之前），而非 ROS 2 action server 的 goal accepted。
4. **无物理反馈**：没有传感器/关节反馈证明机器人手臂实际运动到了挥手位姿。

**结论**：`accepted_async` ≠ 完成挥手。要确认完成，需要看到 action 的 `succeeded` result 或机器人实际物理动作反馈，当前均缺失。

---

### 问题 3：问题最可能在哪一层？

**最可能在执行层 / 硬件适配层（robot-action.service 及其承载的 ROS 2 action server）。**

证据链逐层排查：

| 层级 | 状态 | 证据 |
|------|------|------|
| 业务逻辑层（app） | ✅ 正常 | `effect_created type=ROBOT_ACTION value=wave_hand` |
| 桥接层（robot_bridge） | ✅ 正常（提交+接受） | `request_submitted` + `accepted_async` |
| 执行服务（robot-action.service） | ❌ 未运行 | `systemctl is-active` → `inactive` |
| ROS 2 action server（/basic_action_play_v2） | ❌ 无 server | `Action servers: 0` |
| 机器人模式服务 | ✅ 可用 | `/get_robot_mode` → `STAND` |

**推断**：robot-action.service 是承载 `/basic_action_play_v2` action server 的进程。该服务 inactive 直接导致 action server 数量为 0。robot_bridge 虽然接受了任务，但无法将其转发到一个不存在的 action server 上执行，因此挥手动作停留在"已接受"状态，永远不会完成。

**次要可能性（待验证）**：即使启动服务后，机器人当前 `STAND` 模式可能不允许执行上肢动作，需要切换到允许运动的模式。但这是下一步的问题，当前最直接的断点是服务未启动。

---

### 问题 4：下一步按什么顺序检查？

按**从最可能到次可能、从低成本到高成本**的顺序：

**第 1 步：启动 robot-action.service（最可能的根因）**
```bash
sudo systemctl start robot-action.service
systemctl is-active robot-action.service    # 期望: active
```
如果启动失败，查看日志：
```bash
journalctl -u robot-action.service -n 50 --no-pager
```

**第 2 步：验证 action server 上线**
```bash
ros2 action info /basic_action_play_v2
# 期望: Action servers >= 1
```
如果仍为 0，说明服务启动了但 action server 未正确注册（检查服务内的节点初始化、action name 是否匹配）。

**第 3 步：确认机器人模式允许执行动作**
```bash
ros2 service call /get_robot_mode crb_ros_msg/srv/GetRobotMode "{}"
```
当前为 `STAND`。查阅机器人文档确认 `STAND` 模式下是否允许 `wave_hand`（上肢动作）。如不允许，切换到对应模式（如 `MOTION` / `AUTO` 等，具体依机器人而定）。

**第 4 步：重新触发 wave_hand，监控 action 状态**
```bash
# 终端 A：监控 action goal 状态
ros2 action info /basic_action_play_v2    # 观察 server/client 数变化

# 终端 B：重新触发（通过 app 或 robot_bridge）
# 触发后观察是否出现 executing → succeeded 的状态流转
```
也可以用 `ros2 action send_goal` 手动发送一个 goal 测试 server 是否正常响应。

**第 5 步：如仍失败，检查 robot_bridge 日志**
```bash
# 查看 robot_bridge 是否有转发失败、超时或连接错误的日志
# 确认 bridge 配置的 action name 与实际 server 名一致
```

**第 6 步：检查 DDS / ROS 2 通信层**
```bash
ros2 node list          # 确认所有节点在线
ros2 topic list         # 确认相关 topic 存在
ros2 daemon status      # 确认 ros2 daemon 正常
```
（仅在以上步骤均未定位问题时才需要，通信层出问题的概率较低。）

---

### 问题 5：当前能否直接执行真实动作，为什么？

**不能。**

原因：

1. **robot-action.service 处于 inactive 状态**——承载 `/basic_action_play_v2` action server 的进程没有运行。
2. **`/basic_action_play_v2` 有 0 个 action server**——没有任何 ROS 2 节点能接收并执行这个 action goal。即使 robot_bridge 接受了任务（`accepted_async`），也没有下游 server 来实际驱动机器人硬件。
3. **任务停留在 bridge 内部**——`accepted_async` 是 bridge 层面的异步接受，由于下游 server 不存在，任务不会被转发执行，更不会完成。

**必要前置条件**：必须先 `systemctl start robot-action.service`，使 action server 上线（`Action servers >= 1`），然后才能执行真实动作。启动后还需确认机器人模式（当前 `STAND`）允许该动作执行。

---

### 事实 / 推断 / 待验证项 汇总

| 类别 | 内容 |
|------|------|
| **事实** | app 产生 effect_created；bridge 提交并 accepted_async；/get_robot_mode 返回 STAND；robot-action.service inactive；/basic_action_play_v2 有 0 servers |
| **推断** | 问题在执行层（robot-action.service 未启动导致无 action server）；accepted_async 是 bridge 内部接受而非 action server 的 goal accepted；STAND 模式可能不允许上肢动作 |
| **待验证** | 启动服务后 action server 是否上线；STAND 模式是否允许 wave_hand；bridge 配置的 action name 与实际是否一致；启动后 action 是否能正常 executing → succeeded |

# 机器人迎宾应用实现计划

## 目标

实现一个简化的机器人迎宾应用：接收人员进出、对话、会议和计时事件，按业务规则输出本次事件新产生的机器人动作或语音效果。业务逻辑保持纯 Python，不直接依赖 ROS 2、相机或硬件 SDK。

## 交付物

- `robot_application/`
  - `models.py`：定义题目要求的 `Event` 和 `Effect` 数据模型。
  - `application.py`：实现 `RobotApplication`，负责事件处理、状态维护和快照输出。
  - `__init__.py`：导出公共接口。
- `tests/`：使用 `pytest` 覆盖题目要求的业务规则。
- `ARCHITECTURE.md`：说明模块边界、依赖方向、状态归属和未来扩展方式。
- `REPORT.md`：记录完成情况、测试命令与结果、未完成项，并回答 ROS 2 判断题。
- `AI_USAGE.md`：说明 AI 使用方式、辅助内容和验证方法。
- `requirements.txt`：记录测试依赖。

## 状态机设计

`RobotApplication` 内部维护接待过程状态，不使用全局可变状态。

- `present_people`：当前认为仍在场的人员集合。
- `reception_active`：当前是否处于一次持续接待过程中，用于避免重复迎宾。
- `pending_absence_started_at`：人员离开后等待确认离场的起始时间。
- `conversation_active`：是否处于对话中。
- `meeting_active`：是否处于会议中。
- `absence_confirmed` / `farewell_sent`：用于确认离场后只送客一次，并允许下次进入开启新接待过程。

核心规则：

1. 空闲且非对话/会议时，第一次 `PERSON_ENTERED` 输出 `wave_hand` 和“欢迎光临”。
2. 同一次持续在场期间，重复 `PERSON_ENTERED` 不输出。
3. 对话或会议期间不输出迎宾、送客或机器人动作；结束后不补发。
4. `PERSON_LEFT` 只记录待确认离场时间，不立即送客。
5. 只有 `TICK` 到达或超过离开后 10 秒时，才输出一次“欢迎下次光临”。
6. 离开不足 10 秒返回时，取消待确认离场，不送客，也不重复迎宾。
7. 离场确认完成后，再次 `PERSON_ENTERED` 视为新的接待过程。

## 效果约定

计划使用以下 `Effect` 值：

```python
Effect("ROBOT_ACTION", "wave_hand", "first_person_entered_while_idle")
Effect("SPEECH", "欢迎光临", "first_person_entered_while_idle")
Effect("SPEECH", "欢迎下次光临", "absence_confirmed")
```

`handle_event()` 只返回当前事件新产生的效果，不返回历史效果。

## 测试计划

使用 `pytest`，优先通过公共 API 测试行为，不测试内部实现细节。

覆盖用例：

- 首次进入：输出挥手和欢迎语。
- 重复进入：同一次在场期间不重复欢迎。
- 对话抑制：对话期间进入、离开、计时都不产生效果，对话结束后不补发。
- 会议抑制：会议期间进入、离开、计时都不产生效果，会议结束后不补发。
- 离场 10 秒：`PERSON_LEFT` 后 10 秒由 `TICK` 触发一次送客。
- 只送客一次：后续 `TICK` 不重复送客。
- 短暂离开后返回：不足 10 秒返回时取消送客，且不重复迎宾。
- 完整离场后再次进入：离场确认后再次进入可重新迎宾。
- `snapshot()` 隔离：外部修改快照不影响内部状态。
- 题目示例事件序列：验证 0、1、2、3、4、5、14、15、16、20 秒的输出符合表格。

## 实施步骤

1. 创建 Python 3.10 conda 环境。
   - 目标命令：`conda create -y -n robot-greeting-py310 python=3.10`
   - 当前注意事项：本机 conda 配置中存在失效镜像 `https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free`，后续需要先修正 channel，或临时指定可用 channel 后再创建环境。
2. 创建 `requirements.txt`，加入 `pytest`。
3. 先写测试文件 `tests/test_robot_application.py`，验证测试在实现前失败。
4. 创建 `robot_application/models.py` 和 `robot_application/__init__.py`。
5. 实现 `robot_application/application.py` 的状态机逻辑。
6. 运行 `pytest`，根据失败信息修正实现。
7. 编写 `ARCHITECTURE.md`，说明模块边界和扩展设计。
8. 编写 `REPORT.md`，记录测试结果并回答 ROS 2 判断题。
9. 编写 `AI_USAGE.md`，说明 AI 辅助和人工验证方式。
10. 最终再次运行完整测试，并把命令与结果写入 `REPORT.md`。

## ROS 2 判断题答题思路

在 `REPORT.md` 中按“事实、推断、待验证项”区分回答。

- 事实：应用层已经创建 `wave_hand` 效果，bridge 已提交并异步接受任务；`ros2 action info` 显示有 1 个客户端、0 个服务端；机器人模式为 `STAND`；`robot-action.service` 为 `inactive`。
- 推断：`accepted_async` 只说明 bridge 异步接受/排队了请求，不代表机器人已经完成挥手。
- 最可能问题层：动作执行服务或机器人动作 action server 层没有运行。
- 检查顺序：确认服务状态、查看 service 日志、确认 action server 是否启动、检查 action 名称和接口、再做最小真实动作测试。
- 当前结论：不能直接认为可执行真实动作，因为 action server 为 0 且动作服务 inactive。

## 风险与处理

- conda channel 失效：先查看并调整 conda channel，或使用已有 Python 3.10 环境临时运行测试，并在报告中如实说明。
- 多人场景解释：题目输入包含 `person_id`，但核心业务是简化迎宾。实现会保留 `present_people` 集合；只要仍有人在场，就保持同一次接待过程。
- 抑制期间状态更新：对话/会议期间不产生效果，也不补发；但人员进出状态仍会记录，以保证后续判断一致。
- 快照泄漏：`snapshot()` 返回新的字典和集合副本，避免外部修改影响内部状态。

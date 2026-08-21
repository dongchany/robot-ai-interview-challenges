# 实施报告

## 完成情况

已完成纯 Python 机器人迎宾状态机、公共模型、测试、架构说明、计划、AI 使用记录和 ROS 2 证据判断。未引入 ROS 2、硬件 SDK 或额外框架。

## 设计说明

应用按 `person_id` 保存接待周期。首次进入且不在对话/会议中产生挥手和欢迎语；持续在场或短暂离开返回不重复迎宾。离开后由 `TICK` 在达到 10 秒时产生一次送客语，之后不再重复；抑制期间发生的动作不会在活动结束后补发。

## 测试命令

```text
python -m pytest -q -p no:cacheprovider
python -c "from robot_application import Event, Effect, RobotApplication; print('import ok')"
```

## 测试结果

实际执行结果：`13 passed, 1 warning`。测试覆盖首次/重复迎宾、对话会议抑制、10 秒边界、短暂返回、完整离场、重复事件、多人及匿名人员状态、核心时间线和快照隔离。环境中的第三方 `pytest-asyncio` 插件在 Python 3.14 下产生一条弃用警告，不影响本项目测试结果。

另外执行公共模型和应用导入检查，输出为 `import ok`。

## ROS 2 判断题

### 事实

- `app` 产生了 `ROBOT_ACTION wave_hand` 效果。
- `robot_bridge` 提交了 `task-17`，随后报告 `accepted_async`。
- `/basic_action_play_v2` 当前有 1 个 action client、0 个 action server。
- 机器人模式服务返回 `STAND`。
- `robot-action.service` 状态为 `inactive`。

### 推断

`accepted_async` 只表示某一层接受了异步请求，不表示机器人已经执行完成。最可能的问题在 ROS 2 action 服务端/机器人动作服务未运行，或 bridge 连接到了错误的命名空间/实现。

### 待验证

尚无 action server 的节点详情、bridge 的连接错误/回执、服务日志、命名空间和真实执行反馈，因此不能断言唯一根因。

### 排查顺序

1. 检查 `/basic_action_play_v2` 的 action 类型、完整 `ros2 node list` 和 `ros2 action list/info`。
2. 检查 `robot-action.service` 为什么 inactive 及其日志，确认 action server 是否启动。
3. 检查 bridge 的目标名称、DDS/ROS_DOMAIN_ID、请求 ID 和 completed/failed 回执。
4. 确认 `GetRobotMode` 的 `STAND` 状态满足动作前置条件，再做受控真实动作测试。

### 当前能否执行真实动作

不能直接执行。现有证据显示没有 action server 且动作服务 inactive；在服务端、连接和安全前置条件验证前执行会丢失请求或产生不可控风险。

## 未完成项

无

## 题目未明确处的设计决策

- `effect_type` 采用 `ROBOT_ACTION` 与 `SPEECH`；送客文本采用“欢迎下次光临”，`reason` 分别为 `welcome_person` 和 `person_absent_timeout`。
- 按 `person_id` 独立维护接待周期；`person_id=None` 作为一个匿名人员槽处理。
- 只有 `TICK` 才确认离场超时。如果超时的 `TICK` 发生在对话/会议中，该次送客被确认但不输出，活动结束后不补发。
- 重复的活动开始采用计数，结束事件不会令计数低于零；未知事件类型抛出 `ValueError`。

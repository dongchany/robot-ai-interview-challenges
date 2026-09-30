# 实现报告

## 完成情况

已完成：

- 题目要求的 `Event`、`Effect` 和 `RobotApplication` 公共接口；
- 空闲时首次进入输出 `wave_hand` 和“欢迎光临”；
- 同一次持续在场期间不重复迎宾；
- 对话和会议期间不输出迎宾、送客或机器人动作，结束后不补发；
- 离场达到 10 秒后由 `TICK` 触发一次“送客”；
- 短暂离开后返回不送客、不重复迎宾；
- 完成离场确认后再次进入视为新的接待过程；
- 多个 `person_id` 独立维护；
- `snapshot()` 返回与内部状态隔离的副本；
- 核心模块不依赖 ROS 2、相机或硬件 SDK。

## 测试命令与结果

在项目自带的 Python 3.12.10 虚拟环境中执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

结果：

```text
12 passed
```

测试覆盖首次迎宾、重复进入、对话抑制、会议抑制、10 秒离场和单次送客、短暂返回、完整离场后再次进入、抑制期间不补发、多人员、匿名人员、快照隔离和非法输入。

## 未完成项

题目范围内没有未完成项。真实设备执行、ROS 2 action/service 适配、生产级重试和硬件安全联锁属于外部适配层，不在本题业务核心范围内。

## ROS 2 判断题

### 已证实的事实

1. `app effect_created type=ROBOT_ACTION value=wave_hand`：应用层创建了挥手效果。
2. `robot_bridge request_submitted task_id=task-17 action=wave_hand`：bridge 提交了任务。
3. `robot_bridge accepted_async task_id=task-17`：异步请求被接受进入后续处理链路。
4. `/basic_action_play_v2` 查询显示 `Action clients: 1`、`Action servers: 0`：该查询时没有可见的 action server。
5. `/get_robot_mode` 返回 `mode_name: STAND`：查询接口报告机器人处于站立模式。
6. `systemctl is-active robot-action.service` 返回 `inactive`：该 systemd 服务当前不活跃。

### 推断

- `accepted_async` 不代表机器人已经完成挥手，只表示请求被异步链路接受；
- 问题更可能在 bridge、ROS 2 action server 或机器人动作服务层，而不是应用层效果生成；
- `Action servers: 0` 和服务 `inactive` 是重要异常信号，但不能单独证明唯一根因。

### 待验证项和检查顺序

1. 检查 bridge 的 ROS_DOMAIN_ID、namespace、DDS 网络和 action 名称是否与机器人端一致。
2. 在同一运行环境检查 `ros2 action list -t` 与 `ros2 action info /basic_action_play_v2`，确认 action server 是否启动且类型匹配。
3. 检查 `systemctl status robot-action.service`、服务日志、退出码和依赖服务。
4. 检查 bridge 的 task 状态、超时、错误回调、feedback 和最终 action result，不能只看 `accepted_async`。
5. 确认 `STAND` 模式、急停、安全互锁和动作权限，再做仿真或受控 dry-run。

当前不能直接执行真实挥手：已有证据只到应用效果创建和异步请求接受，且 action server 数量为 0、动作服务 inactive，缺少最终完成回执和安全条件确认。

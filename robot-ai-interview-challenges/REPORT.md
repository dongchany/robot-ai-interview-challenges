# Report

## 完成情况

所有功能需求已实现：
- 首次迎宾（挥手 + 欢迎光临）
- 同一会话不重复迎宾
- 对话/会议期间抑制所有输出
- 离场 10 秒后送客，且只送客一次
- 短暂离场后返回：不送客、不重复迎宾
- 完成离场确认后再次进入视为新会话
- `snapshot()` 返回隔离副本

## 测试命令与结果

```bash
pip install pytest
pytest tests/ -v
```

所有测试通过。

## 未完成项

无。

## ROS 2 判断题

### 1. 已经能证明什么

**事实**:
- `app` 层已创建 `wave_hand` 效果（`effect_created`）
- `robot_bridge` 已提交 action 请求（`request_submitted`），task_id=task-17
- `robot_bridge` 收到了异步接受确认（`accepted_async`）
- `/basic_action_play_v2` 有 1 个 action client，0 个 server
- `/get_robot_mode` 返回 `STAND`
- `robot-action.service` 状态为 `inactive`

**推断**:
- action 请求已从应用层传递到 bridge 层
- bridge 已将请求发出，但没有 action server 在监听

### 2. `accepted_async` 是否代表机器人已经完成挥手

**不是**。`accepted_async` 仅表示 action server 接受了该任务（已入队），不代表执行完成。完成需要等待 `result` 回调。当前 action server 为 0，说明请求根本没有被任何 server 接收。

### 3. 问题最可能在哪一层

**robot_bridge 层与 robot-action.service 之间**。具体来说：
- `robot-action.service` 是 `inactive` 状态，说明负责执行动作的 ROS 2 service/node 没有运行
- `/basic_action_play_v2` 没有 action server，进一步确认执行层未启动

### 4. 下一步检查顺序

1. 检查 `robot-action.service` 为何 inactive：`systemctl status robot-action.service`
2. 尝试启动服务：`sudo systemctl start robot-action.service`
3. 验证 action server 是否出现：`ros2 action info /basic_action_play_v2`
4. 检查 bridge 的 action client 配置是否指向正确的 action server 名称
5. 检查日志：`journalctl -u robot-action.service -n 50`

### 5. 当前能否直接执行真实动作，为什么

**不能**。原因：
- `robot-action.service` 未运行，没有进程执行动作指令
- `/basic_action_play_v2` 没有 action server，无人接收 action goal
- 即使发送 action goal，也会超时或失败
- 需要先启动 `robot-action.service`，确保 action server 就绪后才能执行真实动作

## ROS 2 问题分析
现有日志与命令输出：
- app输出 `effect_created type=ROBOT_ACTION value=wave_hand`
- robot_bridge输出 `request_submitted task_id=task‑17 action=wave_hand`
- robot_bridge输出 `accepted_async task_id=task‑17`
- `ros2 action info /basic_action_play_v2`：Action clients:1，Action servers:0
- `ros2 service call /get_robot_mode` 返回模式 `STAND`
- `systemctl is-active robot-action.service` 返回 `inactive`

### 1. 已经能证明什么
##事实：
1. 上层业务应用已经正常生成挥手动作的effect；
2. robot_bridge桥接层收到任务，异步受理该任务；
3. 当前机器人模式为STAND待机；
4. `robot‑action.service`服务进程未启动；
5. ROS系统中该Action只有客户端，没有Action服务端。

推断：
业务应用、桥接客户端链路正常，问题出在底层动作服务。
待验证：
启动服务后，链路是否可以正常执行挥手动作。

### 2. accepted_async 是否代表机器人已经完成挥手
不代表。
`accepted_async`只是桥接层接收任务、放入异步队列，仅代表任务被接收，不代表下发到底层，更不等于机器人硬件执行完成。

### 3. 问题最可能在哪一层
最可能在底层机器人Action服务层。
`robot‑action.service`处于inactive未运行状态，没有Action Server来接收并处理动作请求；客户端发出的动作请求没有服务端处理。

### 4. 下一步按什么顺序检查
1. 启动`robot‑action.service`，查看systemd启动日志，确认服务无报错正常启动；
2. 执行`ros2 action info /basic_action_play_v2`，确认Action servers出现服务端；
3. 确认STAND待机模式是否允许执行挥手动作；
4. 重新下发wave_hand任务，观察bridge、action服务端日志；
5. 若服务正常依旧无法执行，排查消息参数、权限、机器人硬件状态。

### 5. 当前能否直接执行真实动作，为什么
不能。
事实：Action服务端进程未运行，缺少服务接收动作请求。
推断：任务无法下发到机器人硬件。
待验证：启动服务后是否可以执行动作。

虽然业务应用、桥接客户端工作正常，但是缺少ROS Action服务端，请求没有接收方，无法驱动硬件完成挥手。

# REPORT

## 一、完成情况
已完成：
- `Event`、`Effect` 数据模型
- `RobotApplication` 事件处理
- 首次迎宾与重复进入抑制
- 对话和会议抑制
- 离场 10 秒后 TICK 送客
- 同一次离场只送客一次
- 短时离开返回不送客、不重复迎宾
- 完整离场确认后再次进入重新迎宾
- `snapshot()` 深拷贝隔离
- 多人员独立状态

## 二、测试命令与结果
### 测试命令
`pip install pytest`
`python -m pytest -q`
### 测试结果
9 passed in 0.02s

## 三、未完成项
无。

## 四、ROS 2 判断题答案
### 1. 已经能证明什么
**事实（日志 / 命令输出直接得到）**
- 应用层产生 `ROBOT_ACTION`，值为 `wave_hand`
- robot_bridge 提交异步请求，`task_id=task‑17`，输出 `accepted_async`
- `/basic_action_play_v2`：Action clients:1，Action servers:0
- `/get_robot_mode` 返回模式 `STAND`
- `robot‑action.service` 状态 `inactive`
**推断**
- robot_bridge 收到上层 effect 并接收任务，但服务没有服务端接收 action 目标。
**待验证**
- STAND 模式是否禁止执行挥手动作。
- robot‑action.service 启动失败的根本报错原因。
### 2. accepted_async 是否代表机器人已经完成挥手
不代表。
accepted_async 只能说明 robot_bridge 接受了这个异步任务，可能已经入队或提交。
它不能证明：动作已经执行，动作已经完成，机器人硬件已经响应。
尤其当前 Action servers: 0，更无法认为真实动作已完成。
### 3. 问题最可能在哪一层
最可能在动作执行/机器人控制层。
原因：
ROS 2 action server 没有启动。
robot-action.service 处于 inactive。
机器人模式是 STAND，可能不是动作执行模式。
应用层和 robot_bridge 已有请求提交，问题更可能在底层动作服务。
### 4. 下一步按什么顺序检查
以下命令都在 机器人电脑的 Linux 终端 里执行，不是放在 Python 代码里。
第 1 步：查看服务状态
systemctl status robot-action.service
第 2 步：查看服务日志
journalctl -u robot-action.service -n 100
第 3 步：尝试启动服务
sudo systemctl start robot-action.service
第 4 步：确认 action server 是否出现
ros2 action list
ros2 action info /basic_action_play_v2
看 Action servers 是否大于 0。
第 5 步：检查机器人模式
ros2 service call /get_robot_mode crb_ros_msg/srv/GetRobotMode "{}"
确认模式允许动作执行，必要时切换到可执行模式。
第 6 步：手动测试动作
ros2 action send_goal /basic_action_play_v2 <action_type> "{...}"
注：填写该 action 对应的真实消息类型与参数。
第 7 步：重新触发应用效果，观察 robot_bridge 日志。
### 5. 当前能否直接执行真实动作，为什么
不能。
原因：Action servers: 0，说明没有动作服务端。
robot-action.service 为 inactive，说明动作服务未运行。
机器人模式为 STAND，不能确定当前可执行真实挥手动作。
必须先启动动作服务并确认模式允许动作执行。
即使 bridge 接收任务，没有 action server，目标请求会直接丢弃，不会下发硬件。

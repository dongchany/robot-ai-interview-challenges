## 模块图及依赖方向
```mermaid
flowchart LR
    test[test_robot_app.py 测试用例] --> app[application.py<br>RobotApplication]
    app --> model[models.py<br>Event / Effect / PersonState]
```

依赖方向：测试模块依赖业务应用模块；业务应用依赖数据模型模块；数据模型无外部依赖。

## 系统架构

### 模块划分

1. models.py：数据模型定义

- `Event`：输入事件数据类，包含 event_type、timestamp、person_id；支持事件类型：`PERSON_ENTERED`、`PERSON_LEFT`、`CONVERSATION_STARTED`、`CONVERSATION_ENDED`、`MEETING_STARTED`、`MEETING_ENDED`、`TICK`
- `Effect`：输出动作对象，包含 effect_type、value、reason
- `PersonState`：单人员状态结构体，维护人员状态机 (idle/present/left_pending)、进出时间戳、greeted、farewelled 标记

约束：

- 人员短暂离开后返回，不重复迎宾；
- TICK 时间节拍驱动，执行人员离开超时送客判断；
- snapshot 返回深度拷贝快照，外部修改快照不会篡改实例内部状态。

2. application.py：机器人业务逻辑层

- `RobotApplication`：接收外部事件，更新内部状态，生成 Effect 动作列表返回

业务规则：

1. PERSON_ENTERED：人员进入，空闲状态下首次进入生成 wave_hand 迎宾动作；同一次接待周期不重复迎宾；
2. PERSON_LEFT：人员离场，切换为 left_pending 待送客状态，记录离开时间；
3. CONVERSATION / MEETING 系列事件：更新全局抑制标记，会话 / 会议期间只更新状态、不输出动作；
4. TICK：时间节拍，根据 timestamp 判断离开超时，触发送客 say_goodbye，同一次离场仅送客一次。

### 数据流

外部事件 → RobotApplication.handle_event () → 更新内部 PersonState、会话 / 会议状态 → 生成 Effect 列表返回

## 各模块负责什么、不负责什么

### models.py

负责：

1. 定义不可变输入事件模型`Event`、输出动作模型`Effect`；
2. 定义`PersonState`内部状态结构体，保存人员状态机、时间戳、迎宾、送客标记。

不负责：
业务逻辑、事件分发、超时计算、硬件交互、ROS 相关逻辑。

### application.py

负责：

1. `RobotApplication`接收外部传入事件，`handle_event()`执行业务规则，返回本次事件产生的 Effect 动作列表；
2. 维护人员、会话、会议全部运行时状态；
3. 依靠 TICK 事件与 timestamp 做超时送客判断；
4. `snapshot()`提供深拷贝状态快照，隔离外部修改，防止外部篡改内部状态。

不负责：
读取系统真实时钟、硬件调用、ROS 消息收发、机器人硬件控制。

## 状态归属

1. 人员状态（idle/present/left_pending 状态、greeted 去重标记、farewelled 送客标记、进出时间戳）：归属`RobotApplication`内部字典`person_states`；
2. 对话、会议激活状态：归属`RobotApplication`实例成员变量`in_conversation`、`in_meeting`；
3. 计时：不持有系统时钟，完全依赖外部事件携带的`timestamp`，自身不维护时钟；
4. 迎宾去重标记 greeted：随每个 PersonState 保存在 RobotApplication 内部。

> 
> 所有状态都归属于 RobotApplication 实例，不使用全局变量，多个实例之间状态互相隔离。

## 未来扩展方案（避免大类膨胀）

1. 增加 VIP 迎宾规则
新增独立策略类`GreetPolicy`，将迎宾判断逻辑抽离到策略类。`RobotApplication`仅调用策略接口，不修改主事件处理流程；不同 VIP 规则可以实现不同策略实现类，实现策略替换。
2. 接入 RAG 对话能力
独立新增对话处理模块，接收事件输出对话类 Effect；RobotApplication 只负责接收事件、转发 Effect 输出，不嵌入大模型、RAG 业务代码。
3. 对接 ROS2 导航
上层新增独立`robot_bridge`桥接层；桥接层读取本应用输出的 Effect，转换为 ROS Action/Service 请求下发机器人。
业务层`robot_application`完全不导入任何 ROS 库，业务逻辑与硬件层彻底解耦。
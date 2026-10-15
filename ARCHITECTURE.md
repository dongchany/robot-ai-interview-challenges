# Robot Application Architecture

## 1. 模块图及依赖方向

整体采用事件驱动架构，将业务逻辑、状态管理和机器人硬件执行进行分离。


```mermaid
graph TD

A[Event 输入事件]

B[RobotApplication 业务核心]

C[RobotState 状态管理]

D[Effect 动作结果]

E[RobotBridge 机器人桥接层]

F[ROS 2 / Hardware Layer]


A --> B

B --> C

B --> D

D --> E

E --> F


Event
  |
  v
RobotApplication
  |
  +----> RobotState
  |
  +----> Effect
            |
            v
       RobotBridge
            |
            v
          ROS 2


2. 各模块职责
Event

负责：

描述外部输入事件
提供事件类型和时间信息

例如：

PERSON_ENTERED
PERSON_LEFT
CONVERSATION_STARTED
TICK

不负责：

判断业务逻辑
控制机器人动作
RobotApplication

负责：

接收事件
根据业务规则处理事件
更新内部状态
生成机器人动作效果

例如：

收到：

PERSON_ENTERED

判断：

是否已经欢迎
是否正在会议
是否允许产生动作

然后生成：

wave_hand
欢迎光临
goodbye

不负责：

调用 ROS 2
控制机器人硬件
获取摄像头数据
RobotState

负责：

保存机器人当前业务状态。

包括：

人员状态

例如：

当前是否有人在场
当前人员ID
欢迎状态

例如：

是否已经完成迎宾

用于保证：

同一次持续在场期间不会重复欢迎。

对话状态

例如：

conversation_active

用于判断：

对话期间禁止机器人动作。

会议状态

例如：

meeting_active

用于判断：

会议期间禁止迎宾和送客。

时间状态

例如：

left_timestamp

记录人员离开的时间。

去重状态

例如：

goodbye_sent

保证：

同一次离场只送客一次。

不负责：

产生动作
调用外部系统
Effect

负责：

描述业务层产生的机器人动作请求。

例如：

effect_type:
ROBOT_ACTION


value:
wave_hand

它只表示：

机器人应该执行什么动作。

不负责：

真正执行动作
控制机器人硬件
RobotBridge

负责：

连接业务系统和机器人执行系统。

例如：

将：

Effect(wave_hand)

转换为：

ROS 2 Action Request

不负责：

判断什么时候欢迎
管理人员状态


3. 状态所有权设计

系统中的状态全部由 RobotApplication 持有。

RobotApplication 管理：

人员状态

包括：

是否有人进入
当前人员ID

原因：

迎宾逻辑需要知道当前接待对象。

对话状态

包括：

是否正在对话

原因：

对话期间不能产生迎宾、送客动作。

会议状态

包括：

是否正在会议

原因：

会议期间禁止机器人主动动作。

计时状态

包括：

离开时间 timestamp

原因：

需要通过 TICK 判断是否超过10秒。

去重状态

包括：

是否已经欢迎
是否已经送客

原因：

保证：

同一次进入只欢迎一次
同一次离开只送客一次


4. 未来功能扩展设计
VIP 功能扩展

不直接修改 RobotApplication。

新增：

VIPPolicy

负责：

判断用户是否VIP
提供特殊欢迎策略

结构：

RobotApplication


      |


 VIPPolicy

这样普通用户和VIP逻辑可以分离。

RAG 功能扩展

新增：

KnowledgeService

负责：

查询知识库
提供回答内容

例如：

机器人介绍：

用户提问


↓


RAG查询


↓


生成回答

RobotApplication只负责：

什么时候触发对话。

不负责：

知识检索。

ROS 2 导航扩展

新增：

ROS2NavigationBridge

负责：

将导航任务转换成ROS 2 Action
管理机器人移动请求

例如：

业务层：

go_to_room_A

转换：

ROS 2 Navigation Goal

RobotApplication无需修改。

5. 设计原则总结

本系统遵循：

单一职责

每个模块只负责自己的领域。

业务与硬件解耦

业务层不知道：

ROS 2
摄像头
电机
面向扩展设计

新增功能通过增加模块实现，
避免 RobotApplication 变成包含所有逻辑的大类。

最终结构：

业务事件
    |
    v
业务核心
    |
    v
动作描述
    |
    v
机器人执行系统

实现机器人应用逻辑与底层执行系统分离。



---


这个版本对应题目四个评分点：

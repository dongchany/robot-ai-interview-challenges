# ARCHITECTURE

## 1. 模块图及依赖方向
## Mermaid 的工具
```mermaid
flowchart LR
    models[models.py] --> app[application.py]
    state[state.py] --> app
    app --> tests[tests/test_application.py]  
    models --> tests 
```                       
## 2. 各模块负责什么、不负责什么
2.1 models.py  
负责：定义输入事件 Event，定义输出效果 Effect。
不负责：任何业务判断，状态存储，硬件或 ROS 2 交互。
2.2 state.py
负责：定义单个人物的状态结构 PersonState。
不负责：规则判断，效果生成，对话或会议状态管理。
只做数据载体，不包含任何业务判断逻辑，所有业务分支全部收敛在 application.py**，强化模块职责。
2.3 application.py
负责：接收事件并按类型分发，维护全局状态和人员状态，判断是否应该输出迎宾、送客、机器人动作，返回本次事件新产生的 Effect 列表。
不负责：ROS 2 动作执行，语音合成，相机或硬件 SDK 调用。
2.4 test_application.py
负责：
验证 RobotApplication 的行为是否符合业务规则
覆盖首次迎宾、重复进入抑制、对话/会议抑制、离场 10 秒送客、短时返回、快照隔离、多人员状态独立等场景
通过公开接口 handle_event() 和 snapshot() 测试，不直接操作内部状态
不负责：不参与运行时业务逻辑，不依赖 ROS 2、相机或硬件 SDK，不修改应用内部状态

## 3.谁拥有人、对话、会议、计时和去重状态
### 3.1 人的状态
由 RobotApplication 里的字典 _persons 统一保存。
字典的键是 person_id（没有则用默认键），值是 PersonState 对象。
PersonState 里包含：
present：是否在场
greeted：是否已迎宾
departed_at：离开时间
departure_suppressed：是否被抑制送客
这些字段属于单个人，由 RobotApplication 管理。
### 3.2 对话状态
由 RobotApplication 里的整数 _conversation_depth 保存。
它表示对话嵌套层数，大于 0 就认为正在对话中。
### 3.3 会议状态
由 RobotApplication 里的整数 _meeting_depth 保存。
逻辑和对话一样，表示会议嵌套层数。
### 3.4 计时状态
分三部分：
全局当前时间
由 RobotApplication._current_time 保存，每次事件更新，只增不减。
每个人的离场时间
由 PersonState.departed_at 保存，记录该人离开的时间。
离场超时阈值
由 RobotApplication._absence_timeout_s 保存，默认 10 秒，可配置。
TICK 用 _current_time - departed_at 判断是否超过阈值。
### 3.5 去重状态
去重不是独立状态，而是根据 PersonState 里的 present 和 departed_at 字段判断出来的结果。
人在场时，再收到进入事件，不重复迎宾。
人离开但还没完成离场确认时返回，恢复现场，不迎宾也不送客。
TICK 完成送客后，状态重置，下次进入算新接待。

## 4.未来扩展
### 4.1 VIP 功能
扩展点： 迎宾效果生成之前，增加“欢迎策略”层。
做法：
1.定义一个策略接口：
```python
class GreetingPolicy:
    def greeting_for(self, person_id: str) -> list[Effect]:
        ...
```
2.RobotApplication 在构造时接受一个策略对象。
3.在 _on_person_entered 中，先得到基础迎宾效果，再交给策略增强或替换。
这样 RobotApplication 不知道 VIP 规则，只调用策略。
好处：
新增 VIP 类型只改策略类，不影响状态机。
测试时可以注入假策略。

### 4.2 RAG 集成
扩展点： 对话期间的内容生成。
做法：
1.新增 RagResponder 独立模块，负责调用知识库和生成回答。
2.RobotApplication 不直接调用 RAG。
3.可以在 CONVERSATION_STARTED / CONVERSATION_ENDED 旁路接入 RAG，或者由外部对话管理器调用。
结构：
RobotApplication ── 只处理迎宾/送客
        │
        └── 旁路事件 → 对话管理器 → RagResponder
好处：
RobotApplication 保持简单。
RAG 逻辑独立，便于更换模型或知识库。

### 4.3 ROS 2 导航集成
扩展点： 将 Effect 转换为 ROS 2 指令。
做法：
1.新增 RobotBridge 模块。
2.RobotBridge 监听或接收 Effect。
3.它负责：
ROBOT_ACTION → ROS 2 action goal。
SPEECH → TTS 请求。
FAREWELL → 导航或语音请求。
结构：
RobotApplication → Effect → RobotBridge → ROS 2 / 硬件
好处：
应用层不依赖 ROS 2。
可以单独测试 RobotApplication。
更换机器人平台时只改 RobotBridge。

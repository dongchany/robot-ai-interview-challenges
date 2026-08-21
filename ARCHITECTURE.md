# 架构说明

## 1. 模块图与依赖方向

```mermaid
flowchart LR
    Adapter["事件适配器<br/>相机 / UI / ROS 2 bridge"] --> App["RobotApplication<br/>公共入口与输入校验"]
    App --> State["ReceptionState<br/>接待状态机"]
    App --> Models["models<br/>Event / Effect"]
    State --> Models
    App -->|"返回 Effect"| Consumer["效果消费者"]

    Vip["未来：GreetingPolicy<br/>VIP 策略"] -.注入.-> App
    Rag["未来：ContentProvider<br/>RAG 内容端口"] -.注入.-> Vip
    Ros["未来：ROS 2 EffectSink<br/>硬件适配器"] -.实现.-> Consumer
```

依赖只从外部适配器流向应用和纯业务模块。`robot_application` 不反向依赖 ROS 2、相机、网络或硬件 SDK。

## 2. 模块边界

| 模块 | 负责 | 不负责 |
|---|---|---|
| `models.py` | 定义不可变的 `Event`、`Effect` 公共数据结构 | 状态流转、IO、硬件调用 |
| `state.py` | 人员接待周期、忙碌抑制、离场计时、迎送去重、效果决策 | 事件采集、效果执行、ROS 2 通信 |
| `application.py` | 保持公共接口、校验输入、持有并转发给状态对象、提供隔离快照 | 保存重复业务状态、执行动作 |
| `tests/` | 固定规则、时间边界和公共行为 | 替代真实硬件联调 |

应用采用同步、按调用顺序处理事件的模型；调用方需要串行投递事件。本题是单人接待场景，`person_id` 保留在公共输入模型中，但不建立多人并发状态表。

## 3. 状态归属

`ReceptionState` 实例独占以下私有状态：

- 人员：`person_present`、`greeted`；
- 对话：`conversation_active`；
- 会议：`meeting_active`；
- 计时：`left_at`、`absence_timeout_s`；
- 去重：`greeted` 防止同一周期重复迎宾，`farewell_sent` 防止同一次离场重复送客。

`RobotApplication` 只持有一个状态对象，不复制业务状态。`snapshot()` 由状态对象重新构造只含不可变原语的字典，因此外部修改不会回写内部。

## 4. 扩展方式

### VIP

增加 `GreetingPolicy` 接口并注入应用。普通策略和 VIP 策略分别决定文案或动作组合；状态机只决定“现在是否允许产生迎宾”，不识别会员等级。

### RAG

在策略层注入 `ContentProvider`/`KnowledgeProvider` 端口。核心代码只调用接口取得候选内容，不直接依赖 LLM、向量数据库或网络客户端，并为超时和失败保留固定欢迎语降级路径。

### ROS 2 导航与动作

在应用外定义 `EffectSink`/`RobotPort`，由 `robot_bridge` 适配器把 `Effect` 转换为 ROS 2 Action 或 Service 请求。导航可以增加新的效果类型或值，但业务核心不导入 ROS 2；动作的异步受理、反馈、完成和失败由适配器跟踪。

这种分层把“是否应该做”“说什么”和“如何驱动硬件”分开，避免把身份识别、知识检索和 ROS 2 客户端都堆入 `RobotApplication`。

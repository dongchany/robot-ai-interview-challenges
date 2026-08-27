# Architecture

```mermaid
flowchart LR
  Source[Event source] --> App[RobotApplication]
  App --> Domain[State and policy]
  Domain --> Effects[Effect list]
  Effects --> Bridge[Optional robot bridge]
```

`models.py` 只定义不可变输入/输出数据结构，不依赖外部系统。`application.py` 拥有并维护接待领域状态：当前是否有人、当前接待期间是否已迎宾、离场时间与送客去重标记、对话/会议嵌套计数以及最近时间戳。它只做规则判断，返回本次事件产生的 `Effect`，不执行动作，也不依赖 ROS 2、相机或硬件 SDK。

未来可将策略拆成 `GreetingPolicy`、`DeparturePolicy` 和 `SuppressionPolicy`，由应用编排；VIP 作为独立的 `VisitorClassifier`/策略输入，RAG 作为独立的 `KnowledgeService`，ROS 2 作为消费 `Effect` 的 `robot_bridge` 适配器。这样新增能力通过组合和端口扩展，不把硬件、检索和业务规则塞进一个大类。

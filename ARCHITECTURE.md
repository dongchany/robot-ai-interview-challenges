# ARCHITECTURE.md
## 模块依赖
```mermaid
flowchart LR
    Test[pytest tests] --> App[RobotApplication<br>application.py]
    App --> Models[models.py<br>Event / Effect dataclass]

    EventSource[上层事件源] --> App
    App --> EffectOutput[输出Effect列表]
    EffectOutput --> RobotBridge[RobotBridge<br>ROS2桥接，不在本项目]
# 机器人迎宾应用 — 架构设计

## 模块图

```mermaid
graph TD
    subgraph 外部
        sensors[传感器 / 相机]
        ros2[ROS 2 Bridge]
        hw[硬件 SDK]
    end

    subgraph robot_application
        models[models.py<br/>Event / Effect]
        app[application.py<br/>RobotApplication]
    end

    subgraph 未来扩展
        vip[VIP 插件]
        rag[RAG 对话]
        nav[导航模块]
    end

    sensors -->|Event| app
    app -->|Effect| ros2
    ros2 --> hw

    app -.->|可插拔| vip
    app -.->|可插拔| rag
    app -.->|可插拔| nav
```

## 各模块职责

| 模块 | 负责 | 不负责 |
|---|---|---|
| `models.py` | 定义 `Event` 和 `Effect` 不可变数据结构 | 不包含任何业务逻辑 |
| `application.py` | 状态机：迎宾、送客、对话/会议抑制、去重、计时 | 不依赖 ROS 2、相机、硬件 SDK；不处理 I/O |
| ROS 2 Bridge（外部） | 将 `Effect` 转换为 ROS 2 Action/Service 调用 | 不包含业务规则 |
| 传感器层（外部） | 将传感器数据转换为 `Event` | 不包含业务规则 |

## 状态归属

`RobotApplication` 内部持有以下状态：

| 状态字段 | 含义 | 归属 |
|---|---|---|
| `_person_present` | 当前是否有人在场 | Application |
| `_has_greeted` | 当前接待周期是否已迎宾 | Application |
| `_is_busy` | 是否处于对话/会议中 | Application |
| `_left_at` | 最近一次离场的时间戳 | Application |
| `_has_sent_farewell` | 本次离场是否已送客 | Application |

所有状态均为 Application 私有，外部无法直接访问，只能通过 `handle_event()` 驱动变更，通过 `snapshot()` 获取只读副本。

## 未来扩展

### VIP 识别
- 新增 `VipDetector` 插件，注入到 `RobotApplication`。
- 在 `_handle_person_entered` 中回调插件判定是否 VIP，产生不同的 Effect。
- 不修改核心状态机逻辑。

### RAG 对话
- 新增 `RagEngine` 插件，在空闲时响应语音输入。
- 通过 Effect 将对话请求转发给 ROS 2 Bridge。
- 独立模块，不耦合迎宾逻辑。

### ROS 2 导航
- 新增 `NavigationController` 插件，将 `NAVIGATE` 类型 Effect 转换为 ROS 2 Nav2 Action。
- 与迎宾状态机解耦，仅消费 Effect 输出。

### 扩展原则
- 核心 `RobotApplication` 保持纯状态机，不膨胀为大类。
- 新功能通过 **插件接口** 注入，遵循依赖倒置。
- 每个插件独立可测，不依赖其他插件。

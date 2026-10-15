# ARCHITECTURE.md

## 1. 模块图与依赖方向

```mermaid
flowchart LR
    subgraph External["外部世界（测试/事件源）"]
        EV[Event 事件]
    end

    subgraph Robot["robot_application 业务包（纯 Python，零硬件依赖）"]
        MOD["models.py<br/>Event / Effect 数据契约"]
        APP["application.py<br/>RobotApplication 状态机"]
        ST["state.py<br/>PersonState 内部状态类型"]
    end

    subgraph Tests["tests/"]
        T["test_application.py"]
    end

    EV --> APP
    APP --> MOD
    APP --> ST
    T -->|直接调用公共接口| APP
    T --> MOD
```

依赖规则（只允许向下依赖，禁止反向）：

```
tests/        ──使用──▶  robot_application
robot_application/application.py  ──使用──▶  models.py, state.py
```

- `models.py` 不依赖任何模块；
- `state.py` 只被 `application.py` 使用；
- `application.py` 是唯一“有状态、有行为”的业务类；
- 外部（包括测试与未来的 ROS 2 桥接层）只接触 `Event / Effect / RobotApplication` 三个公共符号。

## 2. 各模块职责边界

| 模块 | 负责 | 不负责 |
| ---- | ---- | ------ |
| `models.py` | 定义不可变的 `Event`（输入）与 `Effect`（输出）数据契约 | 任何业务判断、任何 IO |
| `state.py` | 定义全局状态常量（`IDLE/CONVERSING/MEETING`）、人员状态 `PersonState` 与人员状态常量 | 状态迁移逻辑、输出效果 |
| `application.py` | 状态机编排：事件 → 状态迁移 → 效果；拥有全部可变状态 | 感知、语音合成、ROS 2 通信、相机、任何硬件 SDK |
| `tests/` | 用公共接口验证业务规则 | 内部状态细节（仅通过行为断言） |

## 3. 状态归属（谁拥有什么）

状态机与 PLAN.md 保持一致，分两层：

**全局接待状态（归 `RobotApplication` 拥有）**：空闲 `IDLE` / 对话中 `CONVERSING` / 会议中 `MEETING`。
- 由 `_conversation_active`、`_meeting_active` 两个开关组合表达，`_mode()` 统一导出；
- `CONVERSATION_STARTED/ENDED`、`MEETING_STARTED/ENDED` 驱动其切换；
- `IDLE` 之外即"忙"，迎宾 / 送客 / 动作一律抑制且不补发。

**人员状态（`RobotApplication._people: Dict[Optional[str], PersonState]` 拥有）**：有人 `PRESENT` / 已离开待确认 `LEFT_PENDING` / 不在场 `ABSENT`（初始态）。
- `PersonState.greeting_settled`：本次接待过程“迎宾是否已定案”（已迎宾或被抑制）；
- `PersonState.left_since`：离开时间戳，用于 10 秒计时；
- 用字典按 `person_id` 隔离，互不串扰。

**计时逻辑**：由 `TICK` 事件的 `timestamp` 驱动，在 `_on_tick` 中按 `left_since` 计算；不设独立计时器对象。

**去重逻辑**：由 `presence + greeting_settled + left_since` 三个字段共同表达，无额外全局标志。

单一状态来源：**所有可变状态都在 `RobotApplication` 实例内部**，无全局可变状态；`snapshot()` 用 `copy.deepcopy` 返回，外部修改不影响内部。

## 4. 未来扩展路径（避免“一个大类”）

### 4.1 增加 VIP 识别
- 原则：**不把 VIP 逻辑写进 `application.py`**。
- 方案：新增 `policies/greeting_policy.py`，定义策略接口 `GreetingPolicy.plan(person, context) -> list[Effect]`；
  `RobotApplication` 只持有策略对象（构造注入），在“空闲进入”事件时委托给策略。
- 效果：VIP 的欢迎语、动作与普通客户完全隔离，普通逻辑零改动。

### 4.2 增加 RAG 问答
- 原则：**业务层只产生“意图”效果，不直接调 LLM**。
- 方案：`application.py` 在对话场景输出 `Effect("QUERY_RAG", "请简单介绍本店", ...)`；
  新增 `rag_service.py`（依赖注入的客户端接口）与 `adapters/` 层消费该效果，回调结果再以
  `Event("CONVERSATION_STARTED" / 新回复事件)` 形式回到状态机。
- 效果：RAG 的检索、Prompt 拼装、超时降级都在业务之外，状态机保持可测试。

### 4.3 增加 ROS 2 导航 / 动作执行
- 原则：**业务包保持纯 Python，新增一个适配层做单向翻译**。
- 方案：新增 `robot_bridge/`（依赖 rclpy）：
  - 订阅效果（`ROBOT_ACTION` / `SPEECH`）→ 调用 ROS 2 action / TTS 话题；
  - 把 `/person_detected` 等感知话题翻译成 `Event` 喂给 `RobotApplication`。
- 效果：业务状态机对“动作是否真执行成功”毫不知情，桥接层负责 ROS 2 生命周期、重试、日志。

### 扩展后的模块图

```mermaid
flowchart LR
    APP["application.py 状态机"]
    POL["policies/ 迎宾策略(VIP)"]
    RAG["rag_service.py"]
    BR["robot_bridge/ ROS2 适配层"]

    APP --> POL
    APP -->|QUERY_RAG 效果| BR
    BR -->|RAG 回答回填为事件| APP
    BR -->|ROBOT_ACTION / SPEECH| HW["ROS2 action / TTS"]
    HW -->|person_detected 等| BR
```

边界原则：**越靠近外部世界（感知、执行、网络）越往外走；状态机永远只处理 `Event → Effect`。**

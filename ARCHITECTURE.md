# ARCHITECTURE —— 机器人迎宾应用

## 1. 模块图及依赖方向

依赖方向自上而下，`models` 无任何依赖；业务层不依赖 ROS 2 / 相机 / 硬件。

```mermaid
graph TD
    subgraph 业务模块 robot_application
        APP[application.py<br/>RobotApplication<br/>持状态 / 入口]
        RULES[rules.py<br/>纯业务规则<br/>state+event -> new_state+effects]
        STATE[state.py<br/>ReceptionState<br/>不可变状态容器]
        MODELS[models.py<br/>Event / Effect<br/>不可变数据模型]
    end

    HW[下游 robot_bridge / ROS 2 / 硬件]

    APP --> RULES
    RULES --> STATE
    RULES --> MODELS
    STATE --> MODELS

    APP -. 产出 Effect，由下游消费 .-> HW
```

要点：`HW` 只消费 `APP` 产出的 `Effect`；反向不存在依赖，因此业务模块可独立测试。

## 2. 各模块负责 / 不负责什么

| 模块 | 负责 | 不负责 |
|---|---|---|
| `models.py` | 定义 `Event` / `Effect` 不可变结构 | 任何逻辑、任何状态 |
| `state.py` | 承载接待状态的唯一容器，冻结、不可变 | 规则判断、时间/事件处理 |
| `rules.py` | 把 (状态, 事件, 超时) 映射为 (新状态, 本次新效果) | 持有状态、I/O、ROS 2 |
| `application.py` | 持有当前状态、委托 rules、暴露 `handle_event` / `snapshot` | 业务规则细节、硬件调用 |

## 3. 状态归属

全部状态由 `ReceptionState`（`state.py`）唯一拥有，其余模块只读取、不复制、不写：

- **人**：`person_present`（是否在场，迎宾去重）
- **对话**：`conversation`
- **会议**：`meeting`
- **计时**：`left_at`（离场时间戳，配合 `TICK` 计算是否满 10 秒）
- **去重**：`person_present` 保证迎宾不重复；`pending_farewell` 保证送客只一次

状态转换通过 `dataclasses.replace` 产生新对象，天然满足「不用全局可变状态」与
「snapshot 隔离」两条约束。

## 4. 未来扩展（避免长成一个大类）

- **VIP**：新增独立 `person_registry.py`（提供 `is_vip(person_id)`），在 `rules.py`
  进入分支查询并决定是否追加 VIP 话术。状态最多新增一个字段或由 registry 提供，
  VIP 逻辑不进入 `application`。
- **RAG / 知识检索**：新增独立 `knowledge.py`，在对话处理管道中检索；迎宾状态机
  不关心检索，只产出 `Effect`。二者通过接口注入，而非互相 import。
- **ROS 2 导航 / 更多动作**：已被 `Effect(effect_type=ROBOT_ACTION, value=...)`
  抽象覆盖。新增一个独立 `robot_bridge` 层消费 Effect 并调用 ROS 2；新增动作只是
  增加 Effect 值，业务状态机零改动。

总原则：**新增能力 = 新增模块 + 在 `rules` 里加一条映射，而不是给 `application`
堆方法**。

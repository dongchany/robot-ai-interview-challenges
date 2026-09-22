# PLAN.md — 机器人 AI 应用工程师·第一轮实战计划

## 1. 目标
在 120 分钟内，实现一个**事件驱动、可测试、工程规范**的机器人迎宾应用（Robot Greeter）。
核心交付：`robot_application/` 包（models / application / state / rules）、pytest 测试、
ARCHITECTURE.md、PLAN.md、REPORT.md（含 ROS2 判断题答案）、AI_USAGE.md、requirements.txt。

## 2. 需求确认（与题目原文逐条核对）
### 2.1 输入事件
PERSON_ENTERED / PERSON_LEFT / CONVERSATION_STARTED / CONVERSATION_ENDED /
MEETING_STARTED / MEETING_ENDED / TICK
事件字段：event_type: str, timestamp: float, person_id: Optional[str]

### 2.2 业务规则（以原文为准，含易遗漏项）
1. 空闲时有人进入：输出 wave_hand + welcome_guest。
2. 同一次**持续在场**期间，不重复迎宾。
3. **对话或会议期间**不输出迎宾、送客或机器人动作；**结束后也不补发**。
4. 人员离开满 10 秒后，由 TICK 触发一次 say_goodbye；同一次离场只送客一次。
5. 离开不足 10 秒又返回：**不送客，也不重复迎宾**。
6. 完成离场确认（已送客）后再次进入：视为新的接待过程，重新迎宾。
7. handle_event 只返回本次事件新产生的 Effect，无副作用、不依赖硬件。
8. snapshot 返回内部状态，外部不能修改内部状态。
9. 不使用全局可变状态；不依赖 ROS2 / 相机 / 硬件 SDK。

### 2.3 验收用例（题目原文时间表）
| 时间 | 事件 | 输出 |
|---|---|---|
| 0  | PERSON_ENTERED        | wave_hand + welcome_guest |
| 1  | PERSON_ENTERED        | 无 |
| 2  | CONVERSATION_STARTED  | 无 |
| 3  | PERSON_ENTERED        | 无 |
| 4  | CONVERSATION_ENDED    | 无 |
| 5  | PERSON_LEFT           | 无 |
| 14 | TICK                  | 无（9s < 10s） |
| 15 | TICK                  | say_goodbye（满 10s，一次） |
| 16 | TICK                  | 无（只送客一次） |
| 20 | PERSON_ENTERED        | wave_hand + welcome_guest（新接待过程） |

## 3. 技术选型
- Python 3.10+（本机 3.12.4），仅标准库 dataclasses / typing。
- 测试：pytest 7.4.4（本机已装）。
- 业务零第三方依赖；不引入 ROS2 / LangChain / RAG / YOLO / 大模型 API / FastAPI。

## 4. 项目结构（严格按题目树形）
```
robot_application/
├── robot_application/
│   ├── __init__.py
│   ├── models.py        # Event / Effect 冻结数据类（公共接口，路径不可变）
│   ├── state.py         # RobotState 冻结数据类 + 快照/复制
│   ├── rules.py         # 纯业务规则：event + state -> effects + new_state
│   └── application.py   # RobotApplication：持有状态、转发事件、返回 Effect
├── tests/
│   ├── __init__.py
│   └── test_application.py   # 覆盖全部行为测试 + 验收时间表
├── ARCHITECTURE.md
├── PLAN.md
├── REPORT.md
├── AI_USAGE.md
└── requirements.txt     # pytest>=7.0
```

## 5. 核心设计
### 5.1 模块职责
| 模块 | 负责 | 不负责 |
|---|---|---|
| models.py | 定义 Event / Effect 数据契约（frozen） | 业务逻辑 |
| state.py | 定义内部状态 RobotState（frozen）与副本构造 | 事件处理 |
| rules.py | 纯函数：事件 → (effects, new_state)；所有业务规则 | I/O、状态存储 |
| application.py | 持有状态、调用 rules、对外提供 handle_event/snapshot | 业务判断 |

### 5.2 数据流
Event → RobotApplication.handle_event → rules.apply(event, state)
→ (new_state, effects) → 更新内部状态 → 返回本次 effects 列表。
snapshot() 返回内部状态副本，外部不可修改。

### 5.3 状态机设计
状态字段（全部由 RobotApplication 实例独占，无全局状态）：
- person_present: bool            # 当前是否有人在场
- person_id: Optional[str]        # 在场人员标识
- welcomed: bool                  # 本次在场是否已迎宾（去重）
- conversation_active: bool       # 是否对话中
- meeting_active: bool            # 是否会议中
- last_left_at: Optional[float]   # 最近一次离开时间（计时）
- goodbye_sent: bool              # 本次离场是否已送客（去重）

派生判断：pending_departure = (last_left_at 不为空) and (not goodbye_sent)

| 事件 | 条件 | 输出 Effect | 新状态 |
|---|---|---|---|
| PERSON_ENTERED | 无人 且 无待确认离场（新接待） | 非对话/会议：wave_hand + welcome_guest；对话/会议中：抑制且不补发 | present=True, welcomed=True |
| PERSON_ENTERED | 无人 且 有待确认离场（短离返回） | 无（不送客、不重复迎宾） | 清除待确认离场，保持 welcomed |
| PERSON_ENTERED | 已有人（重复进入） | 无 | 不变 |
| PERSON_LEFT | 有人 | 无 | present=False, last_left_at=now, goodbye_sent=False |
| PERSON_LEFT | 无人 | 无 | 不变 |
| CONVERSATION_STARTED/ENDED | — | 无 | conversation_active 置位/清除 |
| MEETING_STARTED/ENDED | — | 无 | meeting_active 置位/清除 |
| TICK | 有待确认离场 且 elapsed>=10s 且 非对话/会议 | say_goodbye（一次） | goodbye_sent=True |
| TICK | 有待确认离场 且 elapsed>=10s 且 对话/会议中 | 无（抑制，不补发） | goodbye_sent=True |
| TICK | 其他（不足 10s / 有人在场 / 已送客） | 无 | 不变 |
| 未知事件 | — | 无（防御性忽略） | 不变 |

### 5.4 关键规则与边界（决策点）
1. **抑制语义**：对话/会议仅抑制"发送时刻"的动作；被抑制的迎宾/送客永久丢弃（不补发）；10 秒计时持续运行。
2. **10 秒边界**：elapsed >= 10.0 触发（>=，符合验收表 t=5→t=15）。
3. **短离返回**：回来时清除待确认离场（不送客），welcomed 保持 True（不重复迎宾）。
4. **新接待判定**：无人 且 无待确认离场 → 新接待，重新迎宾。
5. **单访客模型**：同时只服务一位访客，person_id 用于标识，不做多访客并发（题目未要求）。
6. **未知事件**：防御性忽略，不抛异常（文档说明）。

### 5.5 扩展方式（不膨胀成一个大类）
- 事件处理器注册表：event_type → 纯函数，新增事件类型只加一个映射项。
- 未来扩展走"新增模块 + 新增事件/Effect"边界：
  - ROS2 节点：外层包一层节点/动作客户端，把 Effect 翻译成 ROS2 action，核心逻辑不动。
  - 导航 / 语音 / LLM / RAG / VIP：各自独立模块与 Effect 类型，RobotApplication 保持薄层。

## 6. 测试计划（pytest）
1. 首次进入：PERSON_ENTERED → wave_hand + welcome_guest。
2. 重复进入：连续两次 PERSON_ENTERED，第二次无输出。
3. 对话抑制：CONVERSATION_STARTED 后 PERSON_ENTERED 无输出，结束后不补发。
4. 会议抑制：MEETING_STARTED 后 PERSON_ENTERED 无输出，结束后不补发。
5. 对话期间离场 + 计时满：TICK 无输出且不补发（只送客一次的边界）。
6. 离场满 10 秒：PERSON_LEFT + TICK(+10) → say_goodbye 一次；再 TICK 无输出。
7. 离场不足 10 秒：PERSON_LEFT + TICK(+5) → 无输出。
8. 短离返回：进入→离开→TICK(+5) 无→再进入→无输出（不送客、不重复迎宾）。
9. 完整流程：进入→对话→离开→满 10s 送客→再次进入→重新迎宾。
10. 题目验收时间表：t=0..20 全序列端到端断言。
11. snapshot() 隔离：修改返回的快照不影响内部状态；快照非内部引用。
12. 公共接口：import 路径符合题目（models / application）。

## 7. 文档计划
- ARCHITECTURE.md：模块图与依赖方向、各模块负责/不负责、状态归属、
  为何不直接依赖 ROS2、ROS2/导航/语音/LLM/RAG/VIP 扩展路径。
- REPORT.md：完成内容、测试方法与命令、测试结果、未完成项、
  后续优化方向 + **ROS2 判断题答案（区分事实/推断/待验证）**。
- AI_USAGE.md：使用的 AI 工具、AI 帮助完成的内容、如何验证 AI 生成代码正确。
- requirements.txt：pytest>=7.0。

## 8. 里程碑（120 分钟）
| 时间 | 任务 |
|---|---|
| 0–15 min | 需求分析 + PLAN.md 定稿 |
| 15–40 min | models / state / rules / application 实现 |
| 40–70 min | 测试编写并全部通过 |
| 70–95 min | ARCHITECTURE / REPORT / AI_USAGE / requirements |
| 95–110 min | 对照题目逐项复核 + 全量回归 |
| 110–120 min | 缓冲与收尾 |

## 9. 风险与备注
- 若为正式面试流程：需 Fork 仓库、candidate/<编号> 分支、15 分钟内提交 PLAN 并建 Draft PR。
  本地练习先按目录结构交付，可在确认后初始化 Git 仓库。
- 抑制语义与单访客模型为设计假设，已在 5.4 明确记录，便于评审理解。
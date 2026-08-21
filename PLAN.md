# PLAN.md — 实施计划

## 1. 任务理解

实现一个简化的机器人迎宾应用，核心是一个事件驱动的状态机：

- **输入**：7 种事件（PERSON_ENTERED / PERSON_LEFT / CONVERSATION_STARTED / CONVERSATION_ENDED / MEETING_STARTED / MEETING_ENDED / TICK）
- **输出**：Effect 列表（action 如 wave_hand，speech 如 欢迎光临 / 再见）
- **6 条业务规则**：迎宾去重、对话/会议抑制、离场 10 秒 TICK 送客、短时返回不送客不重迎宾、离场确认后新接待

同时需要回答 ROS 2 排障判断题，并提交架构文档、测试、计划/报告/AI 使用说明。

## 2. 架构决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 状态管理 | 集中式 ApplicationState | 规则间有交叉（如对话抑制迎宾和送客），集中状态便于统一查询 |
| 事件处理 | 处理器链（EventHandler 协议） | 每类事件独立处理器，主类只做编排，避免大类，便于扩展 VIP/RAG |
| 对话/会议抑制 | 标志位 + is_busy() 统一判断 | 新增"忙碌"上下文只需加标志和处理器，不改抑制逻辑 |
| 对外接口 | 严格保留 models.py / application.py | 题目要求保留导入路径 |
| 硬件依赖 | 零依赖，仅输出 Effect | 题目要求业务模块不直接依赖 ROS 2/相机/硬件 SDK |

## 3. 实施步骤

1. **models.py**：定义 Event / Effect（frozen dataclass），与题目要求完全一致
2. **state.py**：ApplicationState，集中持有在场/对话/会议/离场计时/去重状态，提供语义化转换方法
3. **handlers/**：
   - base.py：EventHandler 协议
   - presence.py：PERSON_ENTERED/LEFT（规则 1/2/5/6）
   - conversation.py：CONVERSATION_STARTED/ENDED（维护标志）
   - meeting.py：MEETING_STARTED/ENDED（维护标志）
   - tick.py：TICK 超时送客（规则 4）
4. **application.py**：RobotApplication，持有状态 + 处理器注册表，实现 handle_event / snapshot / register_handler
5. **tests/**：覆盖题目要求的 6 个测试维度 + 11 步必须场景
6. **ARCHITECTURE.md**：模块图、职责边界、状态所有权、扩展方案
7. **PLAN.md / REPORT.md / AI_USAGE.md / requirements.txt**：提交文档

## 4. 测试计划

使用 pytest + unittest（测试类继承 unittest.TestCase，两者均可运行），至少覆盖：

- [x] 首次迎宾与重复进入
- [x] 对话和会议抑制
- [x] 离场 10 秒及只送客一次
- [x] 短暂离开后返回
- [x] 完整离场后再次进入
- [x] snapshot() 隔离
- [x] 题目给定的 11 步必须场景（端到端）

## 5. 风险与应对

| 风险 | 应对 |
|------|------|
| 规则 3（对话/会议抑制）与规则 4（TICK 送客）交叉 | TickHandler 决策时检查 is_busy()，对话期间不送客；对话结束后离场计时仍有效 |
| 规则 5（短时返回）边界：返回时是否重置 has_greeted | 不重置——同一次持续在场期间不重复迎宾，cancel_departure() 保留 has_greeted |
| snapshot() 外部修改影响内部 | 返回值类型字典拷贝（to_snapshot()），不含可变引用 |
| handle_event() 返回列表被外部修改 | 返回 list(effects) 新列表，不返回内部常量引用 |

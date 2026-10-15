# PLAN.md
## 任务概述
实现机器人迎宾业务应用，基于事件驱动，维护人员接待状态，对话/会议抑制动作，离场超时送客，编写单元测试、架构文档、ROS排查报告。

## 时间拆分（总120min）
1. 0‑15min：阅读需求，写PLAN.md，fork仓库创建candidate/<账号>分支，创建Draft PR
2. 15‑45min：实现models.py数据类，设计状态模型，实现RobotApplication核心业务
3. 45‑85min：编写pytest单元测试，覆盖全部业务case，调试对齐样例时序
4. 85‑100min：编写ARCHITECTURE.md、REPORT.md、AI_USAGE.md、requirements.txt
5. 100‑115min：整体跑测试，校验边界case，检查snapshot不可篡改、无全局变量
6. 115‑120min：整理文件，PR标记Ready for review

## 模块划分
1. robot_application/models.py：Event、Effect dataclass，纯数据，无业务逻辑
2. robot_application/application.py：RobotApplication，持有全部内部状态，处理事件、输出Effect
3. tests/：pytest测试用例

## 关键状态设计
1. 全局状态：会话计数、会议计数，>0时抑制迎宾/送客动作
2. 每个人person_id独立状态：
   - has_greeted：本次在场是否已经迎宾
   - last_left_timestamp：上次PERSON_LEFT时间戳，None代表在场
   - has_farewell：是否已经执行过送客（同一次离场只一次）
3. absence_timeout_s：配置参数，默认10s

## 风险点
1. snapshot返回不能被外部修改内部状态 → 返回深拷贝快照
2. handle_event只返回本次事件产生Effect，不能返回历史effect
3. TICK事件是轮询触发，只有满足「已离场、超时未送客」才产生送客Effect
4. 短暂离开（不足10s返回）：重置离场计时，不送客，不重复迎宾
5. 对话/会议期间所有动作抑制，结束不补发历史动作

## 待验证清单
- [ ] 样例时序完整跑通
- [ ] snapshot外部修改不污染内部状态
- [ ] 所有pytest case全部pass
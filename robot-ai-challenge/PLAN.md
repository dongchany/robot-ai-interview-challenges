# PLAN — 机器人迎宾应用

- 候选人：Chihaya-Anno-desuwa
- 分支：candidate/Chihaya-Anno-desuwa
- 开始：2026-08-22 14:38 (Asia/Shanghai)
- 里程碑：14:53 前提交 PLAN.md + 建 Draft PR；16:38 前完成全部提交并转 Ready for review
- 环境：Python 3.10+、pytest

## 1. 目标

实现一个纯 Python 的简化机器人迎宾应用：接收 7 类事件（PERSON_ENTERED / PERSON_LEFT / CONVERSATION_STARTED / CONVERSATION_ENDED / MEETING_STARTED / MEETING_ENDED / TICK），依据 6 条业务规则输出迎宾/送客效果；配套测试、架构说明、ROS2 故障排查报告。业务模块不依赖 ROS2 / 相机 / 硬件 SDK。

## 2. 业务规则（实现基准）

| # | 规则 | 关键实现点 |
|---|------|-----------|
| 1 | 空闲时有人进入 → `wave_hand` + “欢迎光临” | 无对话/会议活动时进入即迎宾 |
| 2 | 同一持续在场期间不重复迎宾 | Session.welcomed 标记 |
| 3 | 对话/会议期间不迎宾/送客/动作，结束后不补发 | ActivityState 抑制；被抑制的送客静默确认（不再补发） |
| 4 | 离开满 10 秒由 TICK 送客一次 | TICK 时 `timestamp - leave_ts >= absence_timeout_s` |
| 5 | 离开不足 10 秒返回：不送客、不重复迎宾 | 返回时清除 leave_ts，保持 welcomed |
| 6 | 送客完成后再次进入 = 新接待过程 | farewell_sent 后重建 Session |

## 3. 模块设计与状态归属

| 模块 | 职责 | 拥有状态 |
|------|------|---------|
| `robot_application/models.py` | Event / Effect 数据类（题目固定接口） | 无状态 |
| `robot_application/activities.py` | 对话/会议活动开关 | `conversation_active` / `meeting_active` |
| `robot_application/sessions.py` | 单人会话模型 | `present` / `welcomed` / `leave_ts` / `farewell_sent` |
| `robot_application/application.py` | 事件入口、分发、计时判定、snapshot | SessionManager + ActivityState（实例内，无全局可变状态） |

状态归属：人 → sessions；对话/会议 → activities；计时 → application（TICK 判定）；去重 → Session 上的 welcomed / farewell_sent。

## 4. 效果输出约定

- 迎宾：`Effect('ROBOT_ACTION', 'wave_hand', '欢迎光临')`
- 送客：`Effect('ROBOT_ACTION', 'wave_goodbye', '欢迎再来')`
- `handle_event()` 只返回本次事件新产生的效果；`snapshot()` 返回深拷贝，外部修改不影响内部状态。

## 5. 测试计划（tests/，pytest）

1. 首次迎宾与重复进入
2. 对话 / 会议抑制（含结束后不补发）
3. 离场 10 秒送客且只送一次
4. 短暂离开后返回（不送客、不重复迎宾）
5. 完整离场后再进入 = 新接待
6. `snapshot()` 隔离
7. 题目示例事件表（0~20）逐条断言

## 6. 时间表

| 时间 | 里程碑 |
|------|--------|
| 14:38 | 开始 |
| 14:53 | PLAN.md + 目录骨架 → Draft PR |
| 16:30 | 代码、测试、文档全部完成，pytest 全绿 |
| 16:38 | 转 Ready for review，截止 |

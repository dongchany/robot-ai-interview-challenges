# PLAN —— 机器人迎宾应用（第一轮实战）

## 目标

实现一个简化的机器人迎宾应用：根据 `PERSON_ENTERED / PERSON_LEFT /
CONVERSATION_* / MEETING_* / TICK` 事件，产出迎宾（挥手 + 欢迎语）与
送客效果，并严格满足题目 6 条业务规则。

## 模块划分（依赖方向：上层依赖下层，models 无依赖）

```
robot_application/
  models.py       数据模型 Event / Effect（不可变，公共契约）
  state.py        接待状态 ReceptionState（不可变，状态唯一归属）
  rules.py        纯业务规则 (state, event, timeout) -> (new_state, effects)
  application.py  入口 RobotApplication（持状态、委托 rules、提供 snapshot）
tests/
  test_application.py
```

依赖方向：`application → rules → state → models`，业务层不依赖 ROS 2 / 相机 / 硬件。

## 关键状态（由 ReceptionState 统一拥有）

- `person_present` —— 是否有人在场（迎宾去重，规则 2）
- `pending_farewell` —— 是否欠一次送客（送客去重，规则 4）
- `left_at` —— 离场时间戳（10 秒计时）
- `conversation` / `meeting` —— 抑制标志（规则 3）

## 核心规则映射

| 事件 | 处理 |
|---|---|
| 进入（不在场） | 非对话/会议时输出 `wave_hand` + `欢迎光临` |
| 进入（已离场未确认） | 取消送客，不重复迎宾（规则 5） |
| 进入（已在场） | 忽略（规则 2） |
| 离开 | 记录离场，不立即送客（规则 4） |
| TICK（离场满 10 秒） | 送客一次；若在对话/会议中则丢弃且不补发（规则 3） |
| 对话/会议开始结束 | 仅置标志，无输出 |

## 测试计划（pytest）

覆盖：首次迎宾与重复进入、对话/会议抑制、离场 10 秒只送客一次、
短暂离开后返回、完整离场后再次进入、snapshot() 隔离，以及题目示例表回归。

## 时间分配

- 实现核心状态机：~40 min
- 测试：~20 min
- 文档（ARCHITECTURE / REPORT / AI_USAGE）：~30 min
- 收尾与提交：~10 min
- 缓冲：~20 min

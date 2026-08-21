# PLAN

## 目标

实现一个简化的机器人迎宾应用，满足 `ROBOT_AI_APPLICATION_ENGINEER_ROUND1.md` 的全部业务规则与真值表，并通过 `pytest` 覆盖所有要求场景。

## 方法

1. **先写测试（TDD）**：按真值表和业务规则先落测试，确认其先失败，再写实现，直到全绿。
2. **固定公共接口**：`robot_application/models.py`（`Event` / `Effect`）与 `robot_application/application.py`（`RobotApplication`）严格按题目给定签名实现。
3. **纯领域引擎**：把状态与转移逻辑收敛到 `robot_application/engine.py` 的纯函数 `reduce(state, event, timeout) -> (state, effects)`，应用层只做薄壳，避免大类与全局可变状态。
4. **文档与验证**：补 `ARCHITECTURE.md`、`REPORT.md`、`AI_USAGE.md`，并回答 ROS 2 判断题。

## 关键设计决策

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| 状态模型 | `presence ∈ {idle, present, departing, gone}` | 4 个阶段正好区分“接待中 / 等待送客 / 已送客”，规则 1/2/5/6 都落在状态转移上 |
| 离场确认 | 只有 `TICK` 且 `elapsed >= timeout` 才送客，并立刻转入 `gone` | 保证“只送客一次”且不补发 |
| 短暂返回 | `departing -> present` 不迎宾、不送客 | 规则 5；离场确认以 `TICK` 为准 |
| 抑制 | 对话/会议期间不输出任何效果，且状态照常推进 | 规则 3“结束后不补发” |
| 快照隔离 | `snapshot()` 返回新建的 `dict` | 外部修改不影响内部状态 |
| 效果内容 | 迎宾 = `wave_hand` + “欢迎光临”；送客 = “欢迎下次光临” | 题目仅对迎宾给出明确输出，送客采用口语化话术 |

## 步骤与产出

- [x] `tests/test_application.py` — 13 个测试覆盖全部要求
- [x] `robot_application/models.py`、`engine.py`、`application.py`
- [x] `pytest` 全绿
- [x] `ARCHITECTURE.md` / `REPORT.md` / `AI_USAGE.md` / `requirements.txt`

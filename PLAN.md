# 实施计划


## 模块划分

```
robot_application/
  models.py          # Event / Effect 公共模型
  application.py     # 事件编排入口
  effects.py         # 效果构造（与业务规则解耦）
  domain/
    presence.py      # 在场 / 离场时间
    activity.py      # 对话 / 会议抑制
    reception.py     # 迎宾 / 送客去重
tests/
  test_application.py
```

## 状态归属

- **PresenceTracker**：是否在场、`left_at`
- **ActivityTracker**：对话 / 会议标志
- **ReceptionTracker**：本轮是否已迎宾 / 已送客
- **RobotApplication**：编排事件顺序，不持有复杂业务细节

## 业务规则映射

1. 空闲 + 首次进入 → `build_greeting_effects()`
2. 同一次在场 → `ReceptionTracker.greeted`
3. 对话 / 会议期间 → `ActivityTracker.is_blocked` 直接返回空
4. 离场满 10 秒 + TICK → `build_farewell_effects()`，仅一次
5. 10 秒内返回 → 清除 `left_at`，保留 `greeted`
6. 送客完成后再次进入 → `reset_for_new_visit()` 后重新迎宾

## 测试策略

- 用例表驱动复现题目示例时间线
- 单独覆盖会议抑制、短暂返回、`snapshot()` 隔离
- 命令：`pytest -q`

## 风险与应对

- **规则 3「结束后不补发」**：对话开始前若未迎宾，结束后也不补；通过独立用例锁定
- **`snapshot()` 隔离**：返回 frozen dataclass 副本，测试 mutate 不影响内部状态

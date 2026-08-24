# 实施计划

## 时间规划

| 阶段 | 内容 | 预计耗时 |
|---|---|---|
| 1 | 理解需求、梳理状态机 | 10 min |
| 2 | 实现 `models.py` + `application.py` | 15 min |
| 3 | 编写测试用例 | 20 min |
| 4 | 编写 ARCHITECTURE.md | 10 min |
| 5 | 编写 REPORT.md | 10 min |
| 6 | 运行测试、修复问题 | 15 min |
| 7 | 最终检查与提交 | 10 min |

## 状态机设计

```
                    ┌──────────────────────────────────┐
                    │                                  │
                    ▼                                  │
              ┌──────────┐    PERSON_ENTERED    ┌─────┴────────┐
              │   IDLE   │ ──────────────────►  │  GREETING    │
              │          │ ◄──────────────────  │              │
              └──────────┘   farewell done      └──┬───┬───────┘
                    ▲                              │   │
                    │                     PERSON_LEFT  │
                    │                              │   │PERSON_ENTERED
                    │                              ▼   │(no effect)
                    │                       ┌──────────┴──┐
                    │                       │  WAITING    │
                    │                       │  DEPARTURE  │
                    │                       └─────┬───────┘
                    │                             │
                    │                    TICK + 10s elapsed
                    │                             │
                    └─────────────────────────────┘
                         farewell sent
```

### 关键设计决策

1. **去重**：`_has_greeted` 标志位，同一接待周期只迎宾一次，送客重置。
2. **计时**：`_left_at` 记录离场时间戳，TICK 事件对比计算。
3. **抑制**：`_is_busy` 标志位，对话/会议期间阻止所有输出。
4. **不补发**：`_is_busy` 为 True 时 `handle_event` 直接返回空列表，不缓存待发送事件。
5. **snapshot 隔离**：返回纯 dict，所有值均为不可变类型（bool/float/None），外部修改不影响内部。

## 文件结构

```
robot_application/
├── __init__.py
├── models.py          # Event, Effect 数据类
└── application.py     # RobotApplication 状态机
tests/
├── __init__.py
└── test_application.py
ARCHITECTURE.md
PLAN.md
REPORT.md
AI_USAGE.md
requirements.txt
```

# 开发计划（PLAN）

## 1. 需求理解

实现一个简化的机器人迎宾应用：接收 7 类事件，按 6 条业务规则，在特定时刻产生两类效果——迎宾（`wave_hand` + `欢迎光临`）与送客（`wave_hand` + `谢谢光临`）。核心是一个带去重和计时的状态机，且必须严格满足题目给出的时序表。

## 2. 状态模型

集中到 `ReceptionState`：

- `person_present`：人员是否在场；
- `greeted`：本轮接待是否已迎宾（被抑制也算已处理）；
- `in_conversation` / `in_meeting`：是否处于对话/会议；
- `absent_since`：本次离场起始时间（未离场或已确认送客时为 `None`）；
- `farewell_sent`：本次离场是否已送客（被抑制也算已处理）。

## 3. 核心业务规则

1. 空闲时首次进入 → 迎宾（挥手 + 欢迎光临）；
2. 持续在场期间重复 `PERSON_ENTERED` → 不重复迎宾；
3. 对话/会议期间：迎宾、送客、机器人动作全部抑制，结束后不补发；
4. 离场后不立即送客，`TICK` 且离开时长 ≥ 阈值（默认 10s）才送客，一次离场只送一次；
5. 离开不足 10s 又返回 → 取消离场计时、不送客、不重复迎宾（延续原接待）；
6. 离场确认（送客）后再进入 → 视为新接待过程，重新迎宾。

## 4. 模块划分

- `models.py`：`Event` / `Effect`（frozen dataclass）；
- `state.py`：`ReceptionState`（状态 + snapshot 隔离）；
- `application.py`：`RobotApplication`（规则 + 公共接口）。

## 5. 测试策略

用 pytest 覆盖题目要求的 8 类场景，外加核心时序集成测试；断言使用 `(effect_type, value)` 归一化，避免与 `reason` 文案耦合。重点验证 10 秒边界（9.9 不送、10.0 送）、去重、抑制后不补发、snapshot 隔离。

## 6. ROS 2 报告处理方式

不安装 ROS 2、不连硬件。仅基于题目给出的日志证据（`effect_created`、`request_submitted`、`accepted_async`、`ros2 action info`、`ros2 service call`、`systemctl`）做事实/推断/待验证的分层分析，写入 `REPORT.md`。

## 7. 实现顺序

1. 检查仓库与 Python/pytest 环境；
2. 设计状态机与状态转换；
3. 实现 `models.py` → `state.py` → `application.py`；
4. 编写 `tests/test_application.py`；
5. 运行 `pytest`，失败则“现象 → 原因 → 修改 → 验证”循环；
6. 检查代码质量（状态清晰、无全局状态、snapshot 不泄漏、时间边界正确）；
7. 生成 `ARCHITECTURE.md` / `REPORT.md` / `AI_USAGE.md` / `requirements.txt`；
8. 最终验证：`pytest -q` + `git status` + `git diff`。

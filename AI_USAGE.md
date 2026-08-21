# AI_USAGE

## 使用了什么 AI

- Claude Code（Anthropic），本机 CLI 环境，用于需求梳理、状态机设计、代码生成、文档撰写与 ROS 2 判断题分析。

## AI 帮助了什么

1. **梳理业务规则与状态机**：把 6 条业务规则和真值表归纳成 `idle / present / departing / gone` 四态状态机，明确规则 1/2/5/6 分别对应哪些状态转移。
2. **生成代码骨架与实现**：`models.py`、`engine.py`、`application.py` 及 `tests/test_application.py`。
3. **ROS 2 判断题**：从日志中区分事实与推断，定位到“无 action server / 服务未运行”这一层。
4. **文档撰写**：`ARCHITECTURE.md`、`PLAN.md`、`REPORT.md` 的结构与措辞。

## 如何验证结果

- **测试驱动**：先写测试（先失败），再实现（后通过），最终 `python -m pytest tests/ -v` 得到 `13 passed`，覆盖题目全部要求场景与完整真值表。
- **逐条对照**：把真值表逐行在 `test_full_truth_table` 中复现，确保时间 0/1/2/3/4/5/14/15/16/20 的输出与题目完全一致。
- **人工复核**：检查状态机转移（去重、只送客一次、不补发）是否符合业务规则，而非仅依赖 AI 输出。

## 边界说明

AI 仅提供设计与实现辅助；所有代码均经本地运行测试验证，未直接采用未经测试的输出。

# AI_USAGE —— AI 使用说明

## 使用了什么 AI

- Claude Code（CLI 助手）。

## AI 帮助了什么

- 梳理题目规则，整理状态机设计（状态字段与事件转换表）。
- 生成代码骨架：`models / state / rules / application` 与测试用例。
- 生成文档骨架：`ARCHITECTURE / PLAN / REPORT / AI_USAGE`。
- 给出 ROS 2 判断题的分析思路。

## 如何验证结果

- 逐条对照题目 6 条业务规则与示例表，手工推演状态转换是否正确。
- 运行 `python -m pytest -q`，10 个用例全部通过（含题目示例表回归）。
- 用 `dataclasses.replace` / frozen dataclass 验证 snapshot 隔离约束。
- 对 AI 给出的 ROS 2 结论，逐条核对日志与命令输出，区分事实 / 推断 / 待验证项。

（注：以上为模板，请按你实际的使用过程补充或删改，确保与真实情况一致。）

# AI 使用说明

## 使用了什么 AI

使用 OpenAI Codex 辅助阅读题目、拆解计划、编写测试、实现 Python 状态机和生成交付文档。

## AI 帮助了什么

- 将题目要求转化为可执行的 pytest 用例。
- 按 TDD 流程先确认测试失败，再实现业务逻辑。
- 编写 `ARCHITECTURE.md`、`REPORT.md` 和本文件。
- 根据 ROS 2 日志证据区分事实、推断和待验证项。

## 如何验证结果

- 使用目标 conda 环境 `robot-greeting-py310`。
- 通过 `D:\anacanda\envs\robot-greeting-py310\python.exe -m pytest` 运行完整测试。
- 测试覆盖题目列出的核心业务规则和示例事件序列。
- 业务实现保持纯 Python，不直接依赖 ROS 2、相机或硬件 SDK。

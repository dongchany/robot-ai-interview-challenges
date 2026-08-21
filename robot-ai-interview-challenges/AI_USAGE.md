# AI Usage

## 使用的 AI

OpenCode (opencode/mimo-v2-free)

## AI 帮助内容

1. **状态机设计**: 分析业务规则，设计了 `_State` dataclass 和事件处理状态转换逻辑
2. **边界条件推导**: 通过逐条推演题目示例，验证状态机在对话、会议、短暂离场等场景下的正确性
3. **代码实现**: 生成 `models.py`、`application.py` 和测试文件
4. **ROS 2 诊断分析**: 基于日志信息逐层排查，推断问题在 service 未启动层
5. **文档撰写**: 生成 ARCHITECTURE.md、REPORT.md、PLAN.md

## 验证方式

1. 运行 `pytest tests/ -v` 确认所有测试通过
2. 手动对照题目示例表，逐步验证每个事件的输出
3. 检查 `snapshot()` 返回值不影响内部状态
4. Review ROS 2 判断题答案，区分事实与推断

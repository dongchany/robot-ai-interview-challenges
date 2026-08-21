# AI 使用说明

## 使用了什么 AI

- **Cursor Agent（Claude 系列模型）**：用于需求理解、模块设计、代码生成、测试编写与文档撰写。

## AI 帮助了什么

1. **业务规则形式化**：将 6 条规则与示例时间线映射为状态机（presence / activity / reception）。
2. **模块边界设计**：拆分 `domain/` 下三个 tracker，避免单一大类。
3. **测试用例生成**：覆盖题目要求的 6 类场景及示例时间线表驱动测试。
4. **ROS 2 判断题**：区分日志事实、推断与待验证项。
5. **文档**：`ARCHITECTURE.md`、`PLAN.md`、`REPORT.md` 初稿。

## 如何验证结果

1. **功能**：运行 `pytest -q`，全部用例应通过；重点核对题目给定时间线用例 `test_spec_example_trace`。
2. **规则 3（不补发）**：`test_no_compensation_after_conversation_ends` 锁定对话结束后不迎宾。
3. **短暂返回**：`test_brief_leave_does_not_farewell_or_re_greet` 验证 10 秒内返回不送客、不重复迎宾。
4. **snapshot 隔离**：`test_snapshot_is_immutable_and_isolated` 验证外部修改 snapshot 不影响内部状态。
5. **人工走读**：阅读 `application.py` 中 `_handle_person_entered` / `_handle_tick`，对照规则 1–6 逐条确认。
6. **ROS 2 题**：每条结论标注为事实 / 推断 / 待验证，可对照原始命令输出自行复核。
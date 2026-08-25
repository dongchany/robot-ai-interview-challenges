# AI_USAGE

## 使用了什么 AI
- 豆包（Doubao）AI 助手，用于辅助代码生成、架构设计和文档撰写。

## AI 帮助了什么
1. **代码框架生成**：根据任务说明中的公共接口要求，生成 `models.py` 和 `application.py` 的初始结构。
2. **状态机逻辑设计**：辅助梳理 6 条业务规则对应的状态转换，特别是 busy 抑制与离场计时的交互逻辑。
3. **测试用例编写**：根据任务要求的 6 个测试场景，生成对应的 pytest 测试函数。
4. **文档撰写**：辅助生成 ARCHITECTURE.md 中的 Mermaid 模块图和扩展策略说明。
5. **ROS 2 判断题分析**：辅助梳理日志与命令输出的因果关系，区分事实、推断和待验证项。

## 如何验证结果
1. **自动化测试**：编写 21 个 pytest 测试用例，全部通过，覆盖任务要求的所有场景及边界情况。
2. **规格表复现**：`TestSpecScenario::test_full_spec_table` 严格按照任务文档中的时间-事件-输出表逐行验证。
3. **手动代码审查**：逐条核对 6 条业务规则在代码中的实现：
   - 规则 1（空闲迎宾）：`_on_person_entered` 中 `not st.busy` 分支输出 wave_hand + 欢迎光临。
   - 规则 2（不重复迎宾）：`st.person_present` 为 True 时直接返回空列表。
   - 规则 3（busy 抑制不补发）：busy 时进入事件标记 `greeted=True` 但不输出；对话/会议结束时无补发逻辑。
   - 规则 4（10 秒送客 + 去重）：`_on_tick` 中检查 `(timestamp - left_at) >= timeout` 且 `not farewelled`。
   - 规则 5（短暂返回）：`left_at` 不为 None 且时间差 < timeout 时，重置在场状态但不迎宾。
   - 规则 6（新接待过程）：`farewelled=True` 后再次进入时重置 `greeted=False`，正常迎宾。
4. **snapshot 隔离验证**：`TestSnapshotIsolation` 验证修改返回值不影响内部状态。
5. **ROS 2 判断题**：基于给定的日志和命令输出进行逻辑推理，不依赖外部假设。

## AI 未参与的部分
- 最终的代码逻辑审查和测试验证由人工确认。
- Git 提交和 PR 创建由人工操作（或在人工监督下执行）。

# AI_USAGE — 机器人 AI 应用工程师 · 第一轮

## Tools Used

- **ChatGPT**：需求拆解、边界条件分析、架构/测试复核、ROS 2 故障推理与最终提交审计。
- **WorkBuddy**：需求整理、计划与架构草稿、实现和测试协作。

## AI-Assisted Work

AI 参与了以下环节：

- requirements decomposition：拆解业务规则、公共接口、提交要求与评分重点；
- PLAN drafting：梳理状态机、事件处理顺序与 120 分钟执行计划；
- architecture design：区分 reception lifecycle 与 interaction suppression，设计 Effect opportunity / delivery 边界；
- edge-case analysis：检查 `>= 10s`、短暂返回、suppression 中确认离场、无 TICK 返回、重叠 suppression 等场景；
- test design：设计公共接口黑盒契约测试；
- implementation assistance：实现和重构状态机；
- code/document review：检查冗余状态、测试自证风险、接口与文档一致性；
- ROS 2 troubleshooting reasoning：区分事实、推断和待验证项，并给出排查顺序。

## Verification

AI 输出不作为正确性的直接证据，最终结果通过以下方式验证：

1. 逐条对照原题的 6 条业务规则、公共接口和官方完整时序；
2. 使用独立于实现常量的黑盒测试验证输入、Effect 输出和可观察状态；
3. 实际执行 `python -m pytest -q`；
4. 执行 Python 语法编译检查；
5. 人工复核无全局可变状态、无 ROS 2 / camera / hardware SDK 直接依赖、无 suppression queue/replay；
6. 对 ROS 2 判断题严格区分给定事实、合理推断与尚需现场验证的信息。

任何实际未执行的 ROS 2、硬件或 GitHub 操作均不在文档中伪造成已完成。

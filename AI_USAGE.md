# AI_USAGE.md — AI 使用说明

## 1. 使用了什么 AI

使用了豆包（Doubao）AI 助手辅助完成本项目。

## 2. AI 帮助了什么

### 2.1 代码实现

- **需求解析**：将题目中的 6 条业务规则和 11 步测试场景转化为状态机逻辑。
- **架构设计**：建议采用集中式状态 + 处理器链模式，避免大类，便于扩展。
- **代码编写**：辅助生成 `models.py`、`state.py`、`handlers/`、`application.py` 的初始代码。
- **测试编写**：辅助生成覆盖 6 个要求维度 + 11 步场景的测试用例。

### 2.2 文档编写

- **ARCHITECTURE.md**：辅助生成 Mermaid 模块图、职责边界表、状态所有权表、VIP/RAG/ROS 2 扩展方案。
- **PLAN.md**：辅助整理实施计划、架构决策、风险应对。
- **REPORT.md**：辅助整理测试结果，并对 ROS 2 判断题进行证据分析和逐层排查。
- **AI_USAGE.md**：本文件。

### 2.3 问题排查

- 协助分析用户遇到的 `ImportError: attempted relative import with no known parent package` 错误，指出是直接运行包内模块导致，建议使用 `main.py` 入口脚本。
- 协助分析 `SyntaxError: invalid character '（'` 错误，指出是将 Markdown 文档误存为 `.py` 文件导致。

## 3. 如何验证结果

### 3.1 功能验证

- **自动化测试**：运行 `python -m pytest tests/ -v`，8 个测试用例全部通过，包括题目给定的 11 步必须场景。
- **演示入口**：运行 `python main.py`，逐步打印 11 步场景的输出，与题目预期手动对照一致。
- **边界场景**：额外测试了短时返回不送客不重迎宾、会议期间抑制迎宾和送客、自定义超时、snapshot 不可变性、返回列表独立性等。

### 3.2 接口验证

- 确认 `models.py` 的 `Event` / `Effect` 定义与题目要求完全一致（字段名、类型、frozen=True）。
- 确认 `application.py` 的 `RobotApplication` 公共接口与题目要求一致（`__init__` 参数、`handle_event` 签名、`snapshot` 方法）。
- 确认导入路径 `robot_application.models` 和 `robot_application.application` 可正常使用。

### 3.3 架构验证

- 确认业务模块（`robot_application/` 下所有文件）不 import 任何 ROS 2、相机或硬件 SDK。
- 确认无全局可变状态，所有状态封装在 `RobotApplication` 实例的 `ApplicationState` 中。
- 确认 `snapshot()` 返回值类型拷贝，外部修改不影响内部状态（有专门测试用例验证）。
- 确认 `handle_event()` 返回新列表，不暴露内部常量引用（有专门测试用例验证）。

### 3.4 ROS 2 判断题验证

- 对每条结论标注了事实/推断/待验证项，区分直接证据和逻辑推导。
- 关键结论（问题在执行层、accepted_async 不代表完成、不能直接执行真实动作）均有至少两条独立证据支撑。

## 4. 人工审核

所有 AI 生成的代码和文档均经过人工审核：
- 业务规则的 6 条逻辑逐条与题目对照确认。
- 11 步测试场景的每一步输出手动推演确认。
- ROS 2 判断题的证据链逐层排查，确认无逻辑跳跃。
- 代码风格、命名、注释符合 Python 规范。

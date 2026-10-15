# Plan

## 阶段一：核心实现

1. 创建 `robot_application/models.py`，定义 `Event` 和 `Effect` 数据类
2. 创建 `robot_application/application.py`，实现 `RobotApplication` 类
3. 实现事件处理状态机，覆盖所有 7 种事件类型

## 阶段二：测试

4. 编写 `tests/test_robot_application.py`
5. 覆盖：首次迎宾、重复进入、对话抑制、会议抑制、离场超时、只送客一次、短暂离开返回、完整离场后重入、snapshot 隔离
6. 运行 pytest 验证通过

## 阶段三：文档

7. 编写 ARCHITECTURE.md（模块图、状态归属、扩展方向）
8. 编写 REPORT.md（完成情况、测试结果、ROS 2 判断题）
9. 编写 AI_USAGE.md（AI 使用记录）
10. 编写 requirements.txt

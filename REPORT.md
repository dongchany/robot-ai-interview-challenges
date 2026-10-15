# Robot Application Report


## 1. 完成情况


本项目实现了一个简化机器人迎宾应用。


已完成功能：


- 实现事件驱动的机器人业务处理。
- 支持人员进入事件（PERSON_ENTERED）。
- 支持人员离开事件（PERSON_LEFT）。
- 支持对话开始和结束事件（CONVERSATION_STARTED / CONVERSATION_ENDED）。
- 支持会议开始和结束事件（MEETING_STARTED / MEETING_ENDED）。
- 支持时间检查事件（TICK）。
- 实现首次进入自动迎宾。
- 实现同一次持续在场期间不重复迎宾。
- 实现对话和会议期间禁止机器人动作。
- 实现离开超过10秒后触发送客。
- 实现同一次离场只送客一次。
- 实现短暂离开后返回不重复迎宾、不送客。
- 实现完成离场确认后再次进入视为新的接待流程。
- 实现 snapshot 状态隔离。


---

# 2. 测试


## 测试方式


使用 pytest 进行单元测试。


运行命令：


```bash
pytest
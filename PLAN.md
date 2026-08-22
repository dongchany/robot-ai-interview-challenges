## 任务目标
按照题目业务规则实现事件驱动的机器人迎宾应用；实现业务逻辑，编写pytest单元测试覆盖全部业务场景；完成规定交付文档。

输入：6类事件：`PERSON_ENTERED`、`PERSON_LEFT`、`CONVERSATION_STARTED/ENDED`、`MEETING_STARTED/ENDED`、`TICK`
输出：`List[Effect]`，handle_event仅返回本次事件触发产生的效果。

约束：禁止全局可变变量；业务代码不依赖ROS/硬件SDK；snapshot必须深拷贝；禁止git force‑push改写提交历史。

## 实施步骤
1. 模型层：定义frozen不可变的Event、Effect数据模型。
2. 状态设计：设计PersonState，每个人员维护独立状态：`idle` / `present` / `left_pending`，维护greeted、farewelled标记实现动作去重。
3. RobotApplication核心业务类：
   - handle_event：处理全部事件；会话、会议开启时全局抑制动作输出；
   - PERSON_ENTERED：同一次在场只执行一次迎宾；短时间离开返回不复用迎宾；
   - PERSON_LEFT：仅切换状态，不直接送客，送客交由TICK事件驱动；
   - TICK：计算时间差，超时后执行送客，保证单次离场只送客一次；
   - snapshot()：深拷贝输出状态快照，隔离外部修改对内部实例的影响。
4. 单元测试，覆盖场景：
   - 题目提供完整样例时间线（核心用例）
   - 人员重复进入不重复迎宾
   - 会话、会议对动作的抑制，结束不补发动作
   - 离开超时后触发送客、防止多次送客
   - 短暂离开后返回，不送客、不重新迎宾
   - 送客完成后再次进入，重新迎宾
   - snapshot快照隔离正确性
5. 编写交付文档：ARCHITECTURE.md、REPORT.md、AI_USAGE.md，配置requirements.txt。

## 识别到的风险与注意事项
1. TICK事件需要携带person_id，定位对应人员状态，不能全局广播送客。
2. 短暂离开又返回：不能重置greeted标记，避免重复迎宾。
3. 会话/会议期间积压的动作，结束后禁止补发历史动作，严格遵循业务规则。
4. snapshot必须使用deepcopy深拷贝；浅拷贝会导致外部修改污染实例内部状态。
5. farewelled标记保证一次离场只能执行一次送客，避免TICK多次触发重复送客。

## 交付检查清单
- [ ] robot_application完整业务代码
- [ ] pytest全部测试用例执行通过
- [ ] ARCHITECTURE.md：模块、状态机、扩展方案
- [ ] REPORT.md：完成情况、测试结果、ROS问题分析
- [ ] AI_USAGE.md
- [ ] requirements.txt

# REPORT.md

## 1. 完成情况

| 项目 | 状态 | 说明 |
| --- | --- | --- |
| 公共接口 `Event` / `Effect` / `RobotApplication` | ✅ | 路径与签名与题目一致（`models.py` / `application.py`） |
| 六条业务规则 + 场景表 | ✅ | 场景表 10 行逐行断言通过（含 `person_id=None` 参数化） |
| `handle_event` 只返回本次新效果 | ✅ | 每次调用返回新建列表，无跨调用累积 |
| `snapshot()` 隔离 | ✅ | 冻结 dataclass + tuple，有专门测试（含冻结异常断言） |
| 无全局可变状态 | ✅ | 状态全部在实例内，双实例互不串扰测试 |
| 业务模块不依赖 ROS 2/相机/硬件 | ✅ | 全包无任何 SDK import |
| 架构文档 | ✅ | `ARCHITECTURE.md`：模块图、状态归属、VIP/RAG/ROS 2 扩展路径 |
| 测试 | ✅ | 24 项 pytest，全部通过 |

模糊点的裁决（均已记录在 `PLAN.md` 并有测试锁定）：

1. 抑制窗口内离场满 10 秒：状态照常归位（离场确认完成），但不送客、之后不补发；
2. 抑制窗口内进入的人，窗口结束后不补迎宾，直到完整离场后重新进入才迎宾；
3. `person_id=None` 视为一个"匿名人员"组，正常走状态机；
4. 超时判定用 `>=`（t=5 离开，t=15 触发），与场景表一致。

## 2. 测试命令与结果

```bash
python -m pytest -v
```

环境：Windows / Python 3.13.12 / pytest 9.1.1

```
tests/test_farewell.py ......... 7 passed
tests/test_greeting.py ......... 5 passed
tests/test_scenario_table.py ... 2 passed   # 题目场景表（p1 / None 参数化）
tests/test_snapshot.py ......... 4 passed
tests/test_suppression.py ...... 6 passed
-------------------------------
24 passed in 0.12s
```

覆盖题目要求的全部六个必测点：

| 必测点 | 测试 |
| --- | --- |
| 首次迎宾与重复进入 | `test_greeting.py::test_first_enter_greets_once` / `test_repeated_enter_no_greet` |
| 对话和会议抑制 | `test_suppression.py`（含嵌套、不补发、未配对 END） |
| 离场 10 秒及只送客一次 | `test_farewell.py::test_farewell_exactly_at_timeout` / `test_farewell_only_once` |
| 短暂离开后返回 | `test_farewell.py::test_short_absence_then_return` / `test_renewed_leave_restarts_timeout` |
| 完整离场后再次进入 | `test_farewell.py::test_full_cycle_then_reenter_is_new_visit` |
| snapshot 隔离 | `test_snapshot.py`（4 项） |

## 3. 未完成项 / 偏差说明

- 无功能性未完成项。
- Git 提交流程已执行（Fork `houhou0408/robot-ai-interview-challenges` →
  `candidate/houhou0408` 分支 → 推送 → Draft PR → 转正）。
- 如实说明的偏差：
  1. 候选人编号未收到，分支名使用 GitHub 用户名 `houhou0408` 代替；
  2. 开考时未及时拿到仓库地址，PLAN.md 先在本地完成、仓库地址到位后才
     统一提交，因此"开始后 15 分钟内提交 PLAN.md 并创建 Draft PR"的
     Git 时间线要求未严格满足——代码与文档本身在限时内完成，但首个
     commit 晚于 15 分钟，特此说明。

## 4. ROS 2 判断题

先整理证据链，再回答五问。

### 证据（原始日志）

```
app          effect_created type=ROBOT_ACTION value=wave_hand     # ① 应用层
robot_bridge request_submitted task_id=task-17 action=wave_hand    # ② 桥接层
robot_bridge accepted_async task_id=task-17                        # ③ 桥接层

ros2 action info /basic_action_play_v2
  Action clients: 1                                               # ④
  Action servers: 0                                               # ⑤ 关键异常

ros2 service call /get_robot_mode crb_ros_msg/srv/GetRobotMode
  mode_name: STAND                                                # ⑥

systemctl is-active robot-action.service
  inactive                                                        # ⑦ 关键异常
```

### 4.1 已经能证明什么

**事实：**

- ① 应用层逻辑正常：正确产生了 `ROBOT_ACTION / wave_hand` 效果——迎宾业务
  判定没有问题；
- ② 桥接层收到了效果、做了协议翻译、并以 `task-17` 追踪该任务；
- ④ 有 1 个 action client 连接在 `/basic_action_play_v2` 上（大概率就是
  robot_bridge）；
- ⑤ `/basic_action_play_v2` **没有任何 action server**；
- ⑥ 机器人当前模式为 `STAND`；
- ⑦ `robot-action.service` 未运行。

结论（由事实直接推出）：**上游（app → bridge → client）链路是通的，
问题出在执行侧**：动作服务未运行、server 缺失。

### 4.2 `accepted_async` 是否代表机器人已经完成挥手？

**不代表，且很可能连"开始执行"都没发生。** 理由：

- `accepted_async` 从命名看只表示"goal 已异步提交/受理"。在 ROS 2 action
  语义里，goal 被接受（accepted）≠ 执行完成（SUCCEEDED）。完成需要
  result 回调或状态变为 SUCCEEDED 的证据，日志中完全没有；
- 更关键的是矛盾点：⑤ 显示该 action 的 server 数为 **0**。一个没有 server
  的 action 是不可能被真正 accept 的。因此 `accepted_async` 更可能是
  robot_bridge **自己打的本地状态标记**（"我已把 goal 发出去了，不阻塞等待"），
  只代表"提交动作已发起"，甚至可能只是 goal 写进了本地队列/未来得及超时；
- ⑥ 机器人还在 `STAND` 模式、⑦ 执行服务 inactive，没有任何物理执行的迹象。

### 4.3 问题最可能在哪一层

分层：`app（业务） → robot_bridge（协议适配） → ROS 2 action server（执行服务） → 机器人硬件`

**最可能在 ROS 2 执行层：action server 缺失 / robot-action.service 未运行。**

- app 层已被 ① 证明正常；
- bridge 层已被 ②④ 证明至少完成了提交与 client 连接；
- ⑤（servers: 0）与 ⑦（service inactive）互相印证：提供
  `/basic_action_play_v2` 的服务进程没有起来，goal 无处执行；
- 次要存疑点在 bridge 层：它在 server 不存在的情况下仍打出
  `accepted_async`，**没有如实暴露"无人受理/等待超时"的失败**，
  可观测性有问题（但这属于次生问题，不是根因）。

### 4.4 下一步按什么顺序检查

按"从故障证据最近处开始、逐层向上验证"的顺序：

1. **查执行服务为什么没起来（最靠近根因）**
   `systemctl status robot-action.service`、`journalctl -u robot-action.service -n 200`
   看是崩溃退出、依赖未满足还是根本没被拉起；
2. **手动拉起服务后复核 server 注册**
   启动后重跑 `ros2 action info /basic_action_play_v2`，期望 `servers: 1`；
   若仍为 0，检查 action 名/命名空间/remap 与 QoS 兼容性；
3. **澄清 `accepted_async` 语义（防止误判继续向上游蔓延）**
   查 robot_bridge 代码/日志：该日志到底是 server 真正 accept 回调，还是
   本地"已发送"标记；同时确认它对 goal 被拒/超时是否有失败回调——
   这决定 bridge 是否需要修复"假成功"问题；
4. **端到端小动作验证**
   服务起来后先用 CLI 直发一个小 goal：
   `ros2 action send_goal /basic_action_play_v2 <action_type> "{...}"`
   确认 server 侧能执行，再走完整 app → bridge 链路复测 wave_hand；
5. **检查模式仲裁（若前面都正常仍不动）**
   确认 `STAND` 模式下是否允许执行动作（是否存在模式管理器拦截了非
   IDLE/EXECUTING 状态的 goal），必要时查询模式切换逻辑。

### 4.5 当前能否直接执行真实动作？为什么？

**不能。** 原因：

1. **事实**：`/basic_action_play_v2` 无 action server（servers: 0），
   `robot-action.service` inactive——goal 没有执行者，物理上不可能完成挥手；
2. **事实**：机器人处于 `STAND` 模式，未见任何执行中状态；
3. **推断**：此时让 app 重发效果只会重复出现 ②③ 的"假成功"日志，
   问题不会自愈；直接对真机执行动作还绕过了安全性确认（应先在
   受控/低速/有人监护条件下验证）；
4. 必须先完成 4.4 的第 1-2 步（起服务、确认 server 注册），再谈真实执行。

### 4.6 事实 / 推断 / 待验证 清单

| 类别 | 内容 |
| --- | --- |
| **事实** | 三行日志；action info：clients=1 / servers=0；mode=STAND；robot-action.service=inactive |
| **推断** | app 业务逻辑正常；bridge 完成了提交与连接；`accepted_async` 大概率是本地标记而非 server 受理；`robot-action.service` 很可能就是应提供该 action server 的服务 |
| **待验证** | service inactive 的具体原因（崩溃/依赖/未部署）；bridge 调用的 action 名与 `/basic_action_play_v2` 是否一致；`accepted_async` 在 bridge 代码中的确切语义；服务恢复后 goal 能否执行；`STAND` 模式是否还会拦截动作执行 |

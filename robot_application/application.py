"""机器人迎宾应用：业务规则与公共接口。

RobotApplication 是应用入口，持有 ReceptionState 并实现六条业务规则。
本模块只依赖 models 与 state，不依赖 ROS 2、相机或硬件 SDK。
"""
from robot_application.models import Effect, Event
from robot_application.state import ReceptionState


class EventType:
    PERSON_ENTERED = "PERSON_ENTERED"
    PERSON_LEFT = "PERSON_LEFT"
    CONVERSATION_STARTED = "CONVERSATION_STARTED"
    CONVERSATION_ENDED = "CONVERSATION_ENDED"
    MEETING_STARTED = "MEETING_STARTED"
    MEETING_ENDED = "MEETING_ENDED"
    TICK = "TICK"


ROBOT_ACTION = "ROBOT_ACTION"
SPEECH = "SPEECH"
WAVE_HAND = "wave_hand"
GREETING_TEXT = "欢迎光临"
FAREWELL_TEXT = "谢谢光临"


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self.absence_timeout_s = absence_timeout_s
        self._state = ReceptionState()

    def handle_event(self, event: Event) -> list[Effect]:
        """处理一个事件，只返回本次事件新产生的效果。"""
        event_type = event.event_type
        timestamp = event.timestamp

        if event_type == EventType.PERSON_ENTERED:
            return self._on_person_entered()
        if event_type == EventType.PERSON_LEFT:
            return self._on_person_left(timestamp)
        if event_type == EventType.CONVERSATION_STARTED:
            self._state.in_conversation = True
            return []
        if event_type == EventType.CONVERSATION_ENDED:
            self._state.in_conversation = False
            return []
        if event_type == EventType.MEETING_STARTED:
            self._state.in_meeting = True
            return []
        if event_type == EventType.MEETING_ENDED:
            self._state.in_meeting = False
            return []
        if event_type == EventType.TICK:
            return self._on_tick(timestamp)
        raise ValueError(f"未知事件类型: {event_type!r}")

    def snapshot(self) -> dict:
        """返回内部状态的隔离快照（不可反写内部状态）。"""
        return self._state.snapshot()

    # ---- 规则实现 ----

    def _suppressed(self) -> bool:
        """对话或会议期间动作被抑制。"""
        return self._state.in_conversation or self._state.in_meeting

    def _on_person_entered(self) -> list[Effect]:
        state = self._state
        if state.person_present:
            # 规则 2：同一次持续在场期间不重复迎宾
            return []

        state.person_present = True
        # 规则 5：返回即取消待处理的离场计时
        state.absent_since = None

        if self._suppressed():
            # 规则 3：对话/会议期间迎宾被抑制，且结束后不补发
            state.greeted = True
            return []

        if state.farewell_sent:
            # 规则 6：上次离场已确认，视为新的接待过程
            state.greeted = False
            state.farewell_sent = False

        if state.greeted:
            # 规则 5：短暂离开后返回，延续原接待过程，不重复迎宾
            return []

        state.greeted = True
        return [
            Effect(ROBOT_ACTION, WAVE_HAND, "首次迎宾：挥手"),
            Effect(SPEECH, GREETING_TEXT, "首次迎宾：问候语"),
        ]

    def _on_person_left(self, timestamp: float) -> list[Effect]:
        state = self._state
        if not state.person_present:
            # 无人在场时忽略重复离场
            return []
        state.person_present = False
        # 规则 4：不立即送客，记录离场时间，等待 TICK 触发
        state.absent_since = timestamp
        state.farewell_sent = False
        return []

    def _on_tick(self, timestamp: float) -> list[Effect]:
        state = self._state
        if state.person_present or state.absent_since is None:
            # 无人在场或不存在待确认的离场时无事可做
            return []
        if state.farewell_sent:
            # 规则 4：同一次离场只送客一次
            return []

        elapsed = timestamp - state.absent_since
        if elapsed < self.absence_timeout_s:
            # 规则 4：未达阈值不送客
            return []

        # 已满阈值：本次离场确认（送客机会被消费，之后不再补发）
        if self._suppressed():
            # 规则 3：送客被抑制，且结束后不补发
            state.farewell_sent = True
            state.absent_since = None
            return []

        state.farewell_sent = True
        state.absent_since = None
        return [
            Effect(ROBOT_ACTION, WAVE_HAND, "送客：挥手"),
            Effect(SPEECH, FAREWELL_TEXT, "送客：道别语"),
        ]

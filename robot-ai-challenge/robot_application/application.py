"""机器人迎宾应用入口与状态编排。

职责边界：
- 接收事件、分发到对应处理逻辑；
- 拥有全部运行时状态（SessionManager + ActivityState，均在实例内，无全局可变状态）；
- 计时判定（TICK 与离开时间戳的差值）在 application 内完成；
- 不直接依赖 ROS2 / 相机 / 硬件 SDK。
"""

from copy import deepcopy
from typing import Dict, List, Optional

from .activities import ActivityState
from .models import Effect, Event
from .sessions import PersonSession

_ANONYMOUS = "__anonymous__"

WELCOME_ACTION = "wave_hand"
FAREWELL_ACTION = "wave_goodbye"


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s
        self._activities = ActivityState()
        self._sessions: Dict[str, PersonSession] = {}

    # ------------------------------------------------------------------ 入口
    def handle_event(self, event: Event) -> List[Effect]:
        # 先更新活动状态，保证本事件内部判定用的是最新状态
        self._activities.handle(event.event_type)

        if event.event_type == "PERSON_ENTERED":
            return self._on_person_entered(event)
        if event.event_type == "PERSON_LEFT":
            return self._on_person_left(event)
        if event.event_type == "TICK":
            return self._on_tick(event)
        # CONVERSATION_*/MEETING_* 仅更新活动状态，不产生效果
        return []

    # ---------------------------------------------------------------- 迎宾
    def _on_person_entered(self, event: Event) -> List[Effect]:
        key = self._key(event.person_id)
        session = self._sessions.get(key)

        # 完整离场（已送客）后再进入 = 新接待周期
        if session is None or session.farewell_sent:
            session = PersonSession(person_id=event.person_id or _ANONYMOUS)
            self._sessions[key] = session

        # 先回到在场状态并取消离场计时
        session.present = True
        session.leave_ts = None

        # 本次接待周期已处理过迎宾机会：不重复迎宾（也覆盖“短暂离开后返回”）
        if session.welcomed:
            return []

        session.welcomed = True
        # 对话/会议期间不迎宾；welcomed 已置位，结束后也不补发
        if self._activities.any_active:
            return []
        return [Effect("ROBOT_ACTION", WELCOME_ACTION, "欢迎光临")]

    # ---------------------------------------------------------------- 离场
    def _on_person_left(self, event: Event) -> List[Effect]:
        key = self._key(event.person_id)
        session = self._sessions.get(key)
        if session is None or not session.present:
            return []

        session.present = False
        session.leave_ts = event.timestamp  # 进入 10 秒离场计时
        return []

    # ------------------------------------------------------------------ 计时
    def _on_tick(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []
        ts = event.timestamp

        for session in self._sessions.values():
            if session.farewell_sent or session.leave_ts is None:
                continue
            if ts - session.leave_ts >= self._absence_timeout_s:
                # 到点即确认本次离场；无论是否被抑制都不再补发
                session.farewell_sent = True
                session.leave_ts = None
                if not self._activities.any_active:
                    effects.append(Effect("ROBOT_ACTION", FAREWELL_ACTION, "欢迎再来"))
        return effects

    # -------------------------------------------------------------- 快照/隔离
    def snapshot(self):
        """返回内部状态的深拷贝，外部修改不会影响内部状态。"""
        return {
            "sessions": deepcopy(self._sessions),
            "activities": self._activities.snapshot(),
            "absence_timeout_s": self._absence_timeout_s,
        }

    # ------------------------------------------------------------------ 工具
    @staticmethod
    def _key(person_id: Optional[str]) -> str:
        return person_id if person_id is not None else _ANONYMOUS

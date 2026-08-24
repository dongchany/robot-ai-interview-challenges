from .models import Event, Effect


class RobotApplication:
    """机器人迎宾应用。

    状态机驱动，纯业务逻辑，不依赖 ROS 2 / 相机 / 硬件 SDK。
    """

    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s

        self._person_present: bool = False
        self._has_greeted: bool = False
        self._is_busy: bool = False  # 对话或会议中
        self._left_at: float | None = None
        self._has_sent_farewell: bool = False

    def handle_event(self, event: Event) -> list[Effect]:
        """处理事件，只返回本次事件新产生的效果。"""
        effects: list[Effect] = []

        if event.event_type == "PERSON_ENTERED":
            effects = self._handle_person_entered(event)
        elif event.event_type == "PERSON_LEFT":
            effects = self._handle_person_left(event)
        elif event.event_type in ("CONVERSATION_STARTED", "MEETING_STARTED"):
            self._is_busy = True
        elif event.event_type in ("CONVERSATION_ENDED", "MEETING_ENDED"):
            self._is_busy = False
        elif event.event_type == "TICK":
            effects = self._handle_tick(event)

        return effects

    def snapshot(self) -> dict:
        """返回当前状态的快照。

        返回值是纯数据副本，外部修改不会影响内部状态。
        """
        return {
            "person_present": self._person_present,
            "has_greeted": self._has_greeted,
            "is_busy": self._is_busy,
            "left_at": self._left_at,
            "has_sent_farewell": self._has_sent_farewell,
        }

    # ── 内部处理方法 ──────────────────────────────────────────

    def _handle_person_entered(self, event: Event) -> list[Effect]:
        effects: list[Effect] = []

        # 如果之前有人离开但未完成送客，中途返回 → 重置离场状态
        if self._left_at is not None:
            self._person_present = True
            self._left_at = None
            self._has_sent_farewell = False
            return effects  # 规则 5：不重复迎宾

        if self._person_present:
            return effects  # 规则 2：同一次持续在场，不重复迎宾

        # 首次有人进入
        self._person_present = True
        if not self._is_busy and not self._has_greeted:
            self._has_greeted = True
            effects.append(Effect("ROBOT_ACTION", "wave_hand", "greeting"))
            effects.append(Effect("SPEECH", "欢迎光临", "greeting"))

        return effects

    def _handle_person_left(self, event: Event) -> list[Effect]:
        if not self._person_present:
            return []

        self._person_present = False
        self._left_at = event.timestamp
        self._has_sent_farewell = False
        return []  # PERSON_LEFT 本身不产生效果，由 TICK 触发

    def _handle_tick(self, event: Event) -> list[Effect]:
        effects: list[Effect] = []

        if self._is_busy:
            return effects  # 规则 3：对话/会议期间不输出

        if self._person_present:
            return effects  # 人在场，不需要送客

        if self._left_at is None:
            return effects  # 没有离场记录

        elapsed = event.timestamp - self._left_at
        if elapsed >= self._absence_timeout_s and not self._has_sent_farewell:
            self._has_sent_farewell = True
            effects.append(Effect("SPEECH", "再见", "farewell"))
            # 规则 6：完成离场确认，重置状态，下次进入视为新接待
            self._has_greeted = False
            self._left_at = None

        return effects

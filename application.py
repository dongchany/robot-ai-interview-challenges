"""Core robot greeting application.

Implements a simplified receptionist state machine that reacts to person
presence, conversation / meeting lifecycle and periodic TICK events.

Design goals
------------
* No global mutable state – all state lives inside ``RobotApplication``.
* Hardware / ROS / camera concerns are isolated behind the ``Effect``
  boundary; this module never imports them.
* ``handle_event`` returns *only* the effects produced by the current event.
* ``snapshot`` returns a defensive copy so external callers cannot mutate
  internal state.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Optional

from .models import Effect, Event

# ---------------------------------------------------------------------------
# Event type constants
# ---------------------------------------------------------------------------
PERSON_ENTERED = "PERSON_ENTERED"
PERSON_LEFT = "PERSON_LEFT"
CONVERSATION_STARTED = "CONVERSATION_STARTED"
CONVERSATION_ENDED = "CONVERSATION_ENDED"
MEETING_STARTED = "MEETING_STARTED"
MEETING_ENDED = "MEETING_ENDED"
TICK = "TICK"

# ---------------------------------------------------------------------------
# Effect type constants
# ---------------------------------------------------------------------------
ROBOT_ACTION = "ROBOT_ACTION"
SPEECH = "SPEECH"

# Action / speech values
WAVE_HAND = "wave_hand"
WELCOME = "欢迎光临"
FAREWELL = "送客"


@dataclass
class _State:
    """Internal mutable state of the application.

    Attributes:
        person_present: Whether at least one person is currently in the area.
        greeted: Whether the current presence session has already been
            greeted.  ``True`` also covers the case where a person arrived
            during a busy period (suppressed greeting that must not be
           补发 later).
        left_at: Timestamp of the most recent PERSON_LEFT when the person
            is in the "absent but not yet confirmed gone" window.  ``None``
            means the person is present or the absence has been confirmed.
        farewelled: Whether the current absence has already produced a
            farewell effect.  Reset when a new presence session begins.
        conversation_active: Whether a conversation is in progress.
        meeting_active: Whether a meeting is in progress.
    """

    person_present: bool = False
    greeted: bool = False
    left_at: Optional[float] = None
    farewelled: bool = False
    conversation_active: bool = False
    meeting_active: bool = False

    @property
    def busy(self) -> bool:
        """True when a conversation or meeting is active."""
        return self.conversation_active or self.meeting_active


class RobotApplication:
    """Simplified robot greeting application.

    Args:
        absence_timeout_s: How many seconds after PERSON_LEFT before a TICK
            confirms the absence and triggers a farewell.  Defaults to 10.
    """

    def __init__(self, absence_timeout_s: float = 10.0) -> None:
        self._absence_timeout_s = absence_timeout_s
        self._state = _State()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def handle_event(self, event: Event) -> list[Effect]:
        """Process a single event and return newly produced effects.

        Only effects caused by *this* event are returned.  Effects that were
        suppressed because the robot was busy are never补发 later.
        """
        handler = {
            PERSON_ENTERED: self._on_person_entered,
            PERSON_LEFT: self._on_person_left,
            CONVERSATION_STARTED: self._on_conversation_started,
            CONVERSATION_ENDED: self._on_conversation_ended,
            MEETING_STARTED: self._on_meeting_started,
            MEETING_ENDED: self._on_meeting_ended,
            TICK: self._on_tick,
        }.get(event.event_type)

        if handler is None:
            return []
        return handler(event)

    def snapshot(self) -> _State:
        """Return a deep copy of the internal state.

        The returned object is safe for external callers to inspect or even
        mutate – changes will not affect the application's internal state.
        """
        return deepcopy(self._state)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------
    def _on_person_entered(self, event: Event) -> list[Effect]:
        st = self._state

        # Someone already present – never repeat greeting in the same session.
        if st.person_present:
            return []

        # Returning within the absence grace window: cancel the pending
        # farewell, do not greet again (rule 5).
        if st.left_at is not None and (event.timestamp - st.left_at) < self._absence_timeout_s:
            st.person_present = True
            st.left_at = None
            # greeted stays True, farewelled stays False (never triggered)
            return []

        # Brand-new reception session (rule 6).
        st.person_present = True
        st.left_at = None
        st.farewelled = False
        st.greeted = False

        if st.busy:
            # Greeting suppressed; mark as greeted so it is not补发 later.
            st.greeted = True
            return []

        st.greeted = True
        return [
            Effect(ROBOT_ACTION, WAVE_HAND, "空闲状态下首次检测到人员进入，执行挥手迎宾"),
            Effect(SPEECH, WELCOME, "空闲状态下首次检测到人员进入，播报欢迎语"),
        ]

    def _on_person_left(self, event: Event) -> list[Effect]:
        st = self._state
        if not st.person_present:
            return []

        st.person_present = False
        st.left_at = event.timestamp
        # Farewell is deferred to TICK after the absence timeout.
        # If busy, it remains deferred until a TICK arrives while not busy.
        return []

    def _on_conversation_started(self, event: Event) -> list[Effect]:
        self._state.conversation_active = True
        return []

    def _on_conversation_ended(self, event: Event) -> list[Effect]:
        self._state.conversation_active = False
        # No补发 of suppressed greetings / farewells (rule 3).
        return []

    def _on_meeting_started(self, event: Event) -> list[Effect]:
        self._state.meeting_active = True
        return []

    def _on_meeting_ended(self, event: Event) -> list[Effect]:
        self._state.meeting_active = False
        return []

    def _on_tick(self, event: Event) -> list[Effect]:
        st = self._state

        # Only act when there is a pending absence that has not been farewelled.
        if st.left_at is None or st.farewelled:
            return []

        if (event.timestamp - st.left_at) < self._absence_timeout_s:
            return []

        # Absence confirmed.  If busy, suppress the farewell; it will be
        # produced by a later TICK once the robot is no longer busy.
        if st.busy:
            return []

        st.farewelled = True
        st.left_at = None
        return [
            Effect(SPEECH, FAREWELL, "人员离开满10秒，由TICK触发确认离场并送客"),
        ]

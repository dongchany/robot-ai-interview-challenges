from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Optional

from .models import Effect, Event


@dataclass
class _PersonState:
    present: bool = False
    greeting_decided: bool = False
    left_at: Optional[float] = None
    farewell_decided: bool = False


class RobotApplication:
    """Coordinates reception policy without depending on ROS or hardware APIs."""

    def __init__(self, absence_timeout_s: float = 10.0) -> None:
        if absence_timeout_s < 0:
            raise ValueError("absence_timeout_s must be non-negative")
        self._absence_timeout_s = float(absence_timeout_s)
        self._people: dict[Optional[str], _PersonState] = {}
        self._conversation_depth = 0
        self._meeting_depth = 0

    @property
    def _actions_suppressed(self) -> bool:
        return self._conversation_depth > 0 or self._meeting_depth > 0

    def handle_event(self, event: Event) -> list[Effect]:
        if not isinstance(event, Event):
            raise TypeError("event must be an Event")

        handlers = {
            "PERSON_ENTERED": self._person_entered,
            "PERSON_LEFT": self._person_left,
            "CONVERSATION_STARTED": self._conversation_started,
            "CONVERSATION_ENDED": self._conversation_ended,
            "MEETING_STARTED": self._meeting_started,
            "MEETING_ENDED": self._meeting_ended,
            "TICK": self._tick,
        }
        try:
            handler = handlers[event.event_type]
        except KeyError as exc:
            raise ValueError(f"unsupported event type: {event.event_type}") from exc
        return handler(event)

    def snapshot(self) -> dict[str, Any]:
        """Return a detached, inspection-friendly copy of application state."""
        people = {
            person_id: {
                "present": state.present,
                "greeting_decided": state.greeting_decided,
                "left_at": state.left_at,
                "farewell_decided": state.farewell_decided,
            }
            for person_id, state in self._people.items()
        }
        return deepcopy(
            {
                "absence_timeout_s": self._absence_timeout_s,
                "conversation_active": self._conversation_depth > 0,
                "conversation_depth": self._conversation_depth,
                "meeting_active": self._meeting_depth > 0,
                "meeting_depth": self._meeting_depth,
                "people": people,
            }
        )

    def _state_for(self, person_id: Optional[str]) -> _PersonState:
        return self._people.setdefault(person_id, _PersonState())

    def _person_entered(self, event: Event) -> list[Effect]:
        state = self._state_for(event.person_id)
        if state.present:
            return []
        # Returning before timeout resumes the same cycle and cancels pending farewell.
        if state.left_at is not None and not state.farewell_decided:
            state.present = True
            state.left_at = None
            return []

        state.present = True
        state.left_at = None
        state.farewell_decided = False
        state.greeting_decided = True
        if self._actions_suppressed:
            return []
        return [
            Effect("ROBOT_ACTION", "wave_hand", "welcome_person"),
            Effect("SPEECH", "欢迎光临", "welcome_person"),
        ]

    def _person_left(self, event: Event) -> list[Effect]:
        state = self._state_for(event.person_id)
        if not state.present:
            return []
        state.present = False
        state.left_at = event.timestamp
        return []

    def _tick(self, event: Event) -> list[Effect]:
        effects: list[Effect] = []
        for state in self._people.values():
            if state.present or state.left_at is None or state.farewell_decided:
                continue
            if event.timestamp - state.left_at >= self._absence_timeout_s:
                state.farewell_decided = True
                if not self._actions_suppressed:
                    effects.append(
                        Effect("SPEECH", "欢迎下次光临", "person_absent_timeout")
                    )
        return effects

    def _conversation_started(self, _event: Event) -> list[Effect]:
        self._conversation_depth += 1
        return []

    def _conversation_ended(self, _event: Event) -> list[Effect]:
        self._conversation_depth = max(0, self._conversation_depth - 1)
        return []

    def _meeting_started(self, _event: Event) -> list[Effect]:
        self._meeting_depth += 1
        return []

    def _meeting_ended(self, _event: Event) -> list[Effect]:
        self._meeting_depth = max(0, self._meeting_depth - 1)
        return []

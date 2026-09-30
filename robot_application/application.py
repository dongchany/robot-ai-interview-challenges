"""Hardware-independent business rules for the robot reception workflow."""

from copy import deepcopy
from dataclasses import dataclass
import math
from typing import Dict, List, Optional

from .models import Effect, Event


PERSON_ENTERED = "PERSON_ENTERED"
PERSON_LEFT = "PERSON_LEFT"
CONVERSATION_STARTED = "CONVERSATION_STARTED"
CONVERSATION_ENDED = "CONVERSATION_ENDED"
MEETING_STARTED = "MEETING_STARTED"
MEETING_ENDED = "MEETING_ENDED"
TICK = "TICK"

_ALLOWED_EVENTS = {
    PERSON_ENTERED,
    PERSON_LEFT,
    CONVERSATION_STARTED,
    CONVERSATION_ENDED,
    MEETING_STARTED,
    MEETING_ENDED,
    TICK,
}


@dataclass
class _PersonState:
    """Mutable state owned by the application for one visitor identity."""

    present: bool = False
    greeting_decided: bool = False
    absent_since: Optional[float] = None
    farewell_confirmed: bool = False
    farewell_suppressed: bool = False


PersonKey = Optional[str]


class RobotApplication:
    """Process events and return only effects created by the current event.

    This class deliberately knows nothing about ROS 2, cameras, speech
    engines, motion SDKs, transport retries, or physical robot state.
    """

    def __init__(self, absence_timeout_s: float = 10.0):
        timeout = float(absence_timeout_s)
        if not math.isfinite(timeout) or timeout < 0:
            raise ValueError("absence_timeout_s must be finite and non-negative")

        self._absence_timeout_s = timeout
        self._conversation_active = False
        self._meeting_active = False
        self._people: Dict[PersonKey, _PersonState] = {}

    @property
    def _actions_suppressed(self) -> bool:
        return self._conversation_active or self._meeting_active

    def handle_event(self, event: Event) -> List[Effect]:
        """Apply one event and return effects newly created by that event."""

        if event.event_type not in _ALLOWED_EVENTS:
            raise ValueError("unsupported event_type: {!r}".format(event.event_type))

        try:
            timestamp = float(event.timestamp)
        except (TypeError, ValueError) as exc:
            raise ValueError("event timestamp must be numeric") from exc
        if not math.isfinite(timestamp):
            raise ValueError("event timestamp must be finite")

        if event.event_type == PERSON_ENTERED:
            return self._handle_person_entered(event.person_id)
        if event.event_type == PERSON_LEFT:
            return self._handle_person_left(event.person_id, timestamp)
        if event.event_type == TICK:
            return self._handle_tick(timestamp)
        if event.event_type == CONVERSATION_STARTED:
            self._conversation_active = True
            return []
        if event.event_type == CONVERSATION_ENDED:
            self._conversation_active = False
            return []
        if event.event_type == MEETING_STARTED:
            self._meeting_active = True
            return []

        self._meeting_active = False
        return []

    def snapshot(self):
        """Return a detached state view that cannot mutate this application."""

        people = {
            person_id: {
                "present": state.present,
                "greeting_decided": state.greeting_decided,
                "absent_since": state.absent_since,
                "farewell_confirmed": state.farewell_confirmed,
                "farewell_suppressed": state.farewell_suppressed,
            }
            for person_id, state in self._people.items()
        }
        return deepcopy(
            {
                "absence_timeout_s": self._absence_timeout_s,
                "conversation_active": self._conversation_active,
                "meeting_active": self._meeting_active,
                "people": people,
            }
        )

    def _handle_person_entered(self, person_id: PersonKey) -> List[Effect]:
        state = self._people.get(person_id)
        if state is None:
            state = _PersonState()
            self._people[person_id] = state

        if state.present:
            return []

        # Only a confirmed departure starts a new reception lifecycle. A
        # return before confirmation is still the same continuous presence.
        if state.farewell_confirmed:
            state = _PersonState()
            self._people[person_id] = state

        should_greet = not state.greeting_decided and not self._actions_suppressed

        state.present = True
        state.absent_since = None
        state.farewell_confirmed = False
        state.farewell_suppressed = False
        state.greeting_decided = True

        if not should_greet:
            return []

        return [
            Effect("ROBOT_ACTION", "wave_hand", "首次进入且当前空闲"),
            Effect("SPEECH", "欢迎光临", "首次进入且当前空闲"),
        ]

    def _handle_person_left(self, person_id: PersonKey, timestamp: float) -> List[Effect]:
        state = self._people.get(person_id)
        if state is None or not state.present:
            return []

        state.present = False
        state.absent_since = timestamp
        state.farewell_confirmed = False
        # A departure that happens during a conversation/meeting is never
        # replayed after that suppression period ends.
        state.farewell_suppressed = self._actions_suppressed
        return []

    def _handle_tick(self, timestamp: float) -> List[Effect]:
        effects: List[Effect] = []

        for state in self._people.values():
            if state.present or state.absent_since is None or state.farewell_confirmed:
                continue

            elapsed = timestamp - state.absent_since
            if elapsed < self._absence_timeout_s:
                continue

            # Confirmation is consumed exactly once, even if output is
            # suppressed. This prevents repeated TICK effects and catch-up
            # output after a conversation or meeting ends.
            state.farewell_confirmed = True
            if self._actions_suppressed or state.farewell_suppressed:
                continue

            effects.append(
                Effect(
                    "SPEECH",
                    "送客",
                    "离场达到 {:.3g} 秒".format(self._absence_timeout_s),
                )
            )

        return effects


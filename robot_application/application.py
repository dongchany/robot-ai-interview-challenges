from dataclasses import dataclass
from typing import Optional

from .models import Effect, Event


PERSON_ENTERED = "PERSON_ENTERED"
PERSON_LEFT = "PERSON_LEFT"
CONVERSATION_STARTED = "CONVERSATION_STARTED"
CONVERSATION_ENDED = "CONVERSATION_ENDED"
MEETING_STARTED = "MEETING_STARTED"
MEETING_ENDED = "MEETING_ENDED"
TICK = "TICK"

DEFAULT_PERSON_ID = "__anonymous__"


@dataclass
class PersonReceptionState:
    present: bool = False
    greeted_in_current_visit: bool = False
    left_at: Optional[float] = None
    farewell_sent: bool = False


@dataclass
class InteractionState:
    conversation_active: bool = False
    meeting_active: bool = False

    @property
    def suppressing_effects(self) -> bool:
        return self.conversation_active or self.meeting_active


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        if absence_timeout_s < 0:
            raise ValueError("absence_timeout_s must be non-negative")

        self._absence_timeout_s = absence_timeout_s
        self._interaction = InteractionState()
        self._people: dict[str, PersonReceptionState] = {}

    def handle_event(self, event: Event) -> list[Effect]:
        if event.event_type == PERSON_ENTERED:
            return self._handle_person_entered(event)
        if event.event_type == PERSON_LEFT:
            return self._handle_person_left(event)
        if event.event_type == CONVERSATION_STARTED:
            self._interaction.conversation_active = True
            return []
        if event.event_type == CONVERSATION_ENDED:
            self._interaction.conversation_active = False
            return []
        if event.event_type == MEETING_STARTED:
            self._interaction.meeting_active = True
            return []
        if event.event_type == MEETING_ENDED:
            self._interaction.meeting_active = False
            return []
        if event.event_type == TICK:
            return self._handle_tick(event)

        raise ValueError(f"unsupported event_type: {event.event_type}")

    def snapshot(self):
        return {
            "absence_timeout_s": self._absence_timeout_s,
            "interaction": {
                "conversation_active": self._interaction.conversation_active,
                "meeting_active": self._interaction.meeting_active,
                "suppressing_effects": self._interaction.suppressing_effects,
            },
            "people": {
                person_id: {
                    "present": state.present,
                    "greeted_in_current_visit": state.greeted_in_current_visit,
                    "left_at": state.left_at,
                    "farewell_sent": state.farewell_sent,
                }
                for person_id, state in self._people.items()
            },
        }

    def _handle_person_entered(self, event: Event) -> list[Effect]:
        state = self._state_for(event.person_id)

        if state.present:
            return []

        if state.left_at is not None and not state.farewell_sent:
            state.present = True
            state.left_at = None
            return []

        state.present = True
        state.left_at = None
        state.farewell_sent = False

        if self._interaction.suppressing_effects:
            state.greeted_in_current_visit = True
            return []

        if state.greeted_in_current_visit:
            return []

        state.greeted_in_current_visit = True
        return [
            Effect("ROBOT_ACTION", "wave_hand", "person_entered_while_idle"),
            Effect("SPEECH", "欢迎光临", "person_entered_while_idle"),
        ]

    def _handle_person_left(self, event: Event) -> list[Effect]:
        state = self._state_for(event.person_id)
        state.present = False
        state.left_at = event.timestamp
        state.farewell_sent = False
        return []

    def _handle_tick(self, event: Event) -> list[Effect]:
        effects: list[Effect] = []

        for state in self._people.values():
            if not self._is_absence_due(state, event.timestamp):
                continue

            if self._interaction.suppressing_effects:
                self._close_visit(state, farewell_sent=True)
                continue

            effects.append(Effect("SPEECH", "欢迎下次光临", "absence_confirmed"))
            self._close_visit(state, farewell_sent=True)

        return effects

    def _state_for(self, person_id: Optional[str]) -> PersonReceptionState:
        normalized_person_id = person_id or DEFAULT_PERSON_ID
        if normalized_person_id not in self._people:
            self._people[normalized_person_id] = PersonReceptionState()
        return self._people[normalized_person_id]

    def _is_absence_due(self, state: PersonReceptionState, now: float) -> bool:
        if state.present or state.left_at is None or state.farewell_sent:
            return False
        return now - state.left_at >= self._absence_timeout_s

    def _close_visit(self, state: PersonReceptionState, farewell_sent: bool) -> None:
        state.present = False
        state.greeted_in_current_visit = False
        state.left_at = None
        state.farewell_sent = farewell_sent

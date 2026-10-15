# robot_application/application.py
import copy
from dataclasses import dataclass
from typing import Dict, List
from typing import Optional

from robot_application.models import Event, Effect


@dataclass
class PersonState:
    has_greeted: bool = False
    last_left_timestamp: Optional[float] = None
    has_farewell: bool = False


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s
        self._conversation_count: int = 0
        self._meeting_count: int = 0
        self._person_states: Dict[str, PersonState] = {}

    def handle_event(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []
        e_type = event.event_type
        pid = event.person_id
        ts = event.timestamp

        is_suppressed = (self._conversation_count > 0) or (self._meeting_count > 0)

        if e_type == "CONVERSATION_STARTED":
            self._conversation_count += 1
        elif e_type == "CONVERSATION_ENDED":
            if self._conversation_count > 0:
                self._conversation_count -= 1
        elif e_type == "MEETING_STARTED":
            self._meeting_count += 1
        elif e_type == "MEETING_ENDED":
            if self._meeting_count > 0:
                self._meeting_count -= 1

        elif e_type == "PERSON_ENTERED":
            if pid is None:
                return effects
            if pid not in self._person_states:
                self._person_states[pid] = PersonState()
            p_state = self._person_states[pid]
            p_state.last_left_timestamp = None
            p_state.has_farewell = False

            if not is_suppressed and not p_state.has_greeted:
                effects.append(Effect(
                    effect_type="wave_hand",
                    value="欢迎光临",
                    reason="person entered and idle, first greet in current presence"
                ))
                p_state.has_greeted = True

        elif e_type == "PERSON_LEFT":
            if pid is None:
                return effects
            if pid not in self._person_states:
                self._person_states[pid] = PersonState()
            p_state = self._person_states[pid]
            p_state.last_left_timestamp = ts

        elif e_type == "TICK":
            for p_state in self._person_states.values():
                if p_state.last_left_timestamp is None:
                    continue
                if p_state.has_farewell:
                    continue
                if is_suppressed:
                    continue
                delta = ts - p_state.last_left_timestamp
                if delta >= self._absence_timeout_s:
                    effects.append(Effect(
                        effect_type="say_farewell",
                        value="再见",
                        reason="person left over timeout, trigger farewell via TICK"
                    ))
                    p_state.has_farewell = True
        return effects

    def snapshot(self):
        snap = {
            "absence_timeout_s": self._absence_timeout_s,
            "conversation_count": self._conversation_count,
            "meeting_count": self._meeting_count,
            "person_states": copy.deepcopy(self._person_states)
        }
        return snap

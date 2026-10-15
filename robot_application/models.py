from dataclasses import dataclass
from enum import Enum
from typing import Optional


class State(Enum):
    IDLE = "idle"
    GREETING = "greeting"
    CONVERSATION = "conversation"
    WAITING_GOODBYE = "waiting_goodbye"


@dataclass(frozen=True)
class Event:
    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    effect_type: str
    value: str
    reason: str

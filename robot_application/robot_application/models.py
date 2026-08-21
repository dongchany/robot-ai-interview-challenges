"""Core data contracts for the robot greeter application.

``Event`` objects are produced by perception/system components and consumed by
``RobotApplication.handle_event``; the application responds with a list of
``Effect`` objects describing the robot actions requested for this event.
Both types are frozen so they cannot be mutated after creation.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Event:
    """An input event emitted by perception or system components."""

    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    """A robot action requested by the application logic."""

    effect_type: str
    value: str
    reason: str
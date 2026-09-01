"""Public data model: input events and output effects.

This module is part of the fixed public interface and depends on nothing else.
"""

from dataclasses import dataclass
from typing import Optional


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



from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Event:
      """An incoming event from sensors / timers / higher-level services."""
      event_type: str
      timestamp: float
      person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
      """An output effect produced by the application."""
      effect_type: str
      value: str
      reason: str
  

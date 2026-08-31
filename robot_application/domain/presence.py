from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class PresenceState:
    is_present: bool = False
    left_at: Optional[float] = None

    def snapshot(self) -> PresenceState:
        return replace(self)


class PresenceTracker:
    """Tracks whether a person is on-site and when they last left."""

    def __init__(self) -> None:
        self._state = PresenceState()

    @property
    def is_present(self) -> bool:
        return self._state.is_present

    @property
    def left_at(self) -> Optional[float]:
        return self._state.left_at

    def on_enter(self) -> None:
        self._state = PresenceState(is_present=True, left_at=None)

    def on_leave(self, timestamp: float) -> None:
        self._state = PresenceState(is_present=False, left_at=timestamp)

    def snapshot(self) -> PresenceState:
        return self._state.snapshot()

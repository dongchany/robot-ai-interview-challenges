from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ActivityState:
    in_conversation: bool = False
    in_meeting: bool = False

    @property
    def is_blocked(self) -> bool:
        return self.in_conversation or self.in_meeting

    def snapshot(self) -> ActivityState:
        return replace(self)


class ActivityTracker:
    """Tracks conversation and meeting modes that suppress robot output."""

    def __init__(self) -> None:
        self._state = ActivityState()

    @property
    def is_blocked(self) -> bool:
        return self._state.is_blocked

    def on_conversation_started(self) -> None:
        self._state = replace(self._state, in_conversation=True)

    def on_conversation_ended(self) -> None:
        self._state = replace(self._state, in_conversation=False)

    def on_meeting_started(self) -> None:
        self._state = replace(self._state, in_meeting=True)

    def on_meeting_ended(self) -> None:
        self._state = replace(self._state, in_meeting=False)

    def snapshot(self) -> ActivityState:
        return self._state.snapshot()

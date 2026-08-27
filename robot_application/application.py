from __future__ import annotations

from copy import deepcopy

from .models import Effect, Event


class RobotApplication:
    """A deterministic, hardware-independent receptionist state machine.

    Presence is aggregated because the exercise describes one reception area.
    Conversation and meeting are modeled as independent nesting counters so a
    malformed duplicate start/end pair cannot accidentally re-enable actions.
    """

    _SUPPORTED_EVENTS = {
        "PERSON_ENTERED",
        "PERSON_LEFT",
        "CONVERSATION_STARTED",
        "CONVERSATION_ENDED",
        "MEETING_STARTED",
        "MEETING_ENDED",
        "TICK",
    }

    def __init__(self, absence_timeout_s: float = 10.0):
        if absence_timeout_s < 0:
            raise ValueError("absence_timeout_s must be non-negative")
        self._timeout = float(absence_timeout_s)
        self._present = False
        self._greeted = False
        self._left_at: float | None = None
        self._departure_confirmed = False
        self._conversation_count = 0
        self._meeting_count = 0
        self._last_timestamp: float | None = None

    @property
    def _blocked(self) -> bool:
        return self._conversation_count > 0 or self._meeting_count > 0

    def handle_event(self, event: Event) -> list[Effect]:
        if event.event_type not in self._SUPPORTED_EVENTS:
            raise ValueError(f"unsupported event type: {event.event_type}")
        if event.timestamp < 0:
            raise ValueError("event timestamp must be non-negative")
        self._last_timestamp = event.timestamp

        if event.event_type == "PERSON_ENTERED":
            return self._entered()
        if event.event_type == "PERSON_LEFT":
            return self._left(event.timestamp)
        if event.event_type == "TICK":
            return self._tick(event.timestamp)
        if event.event_type == "CONVERSATION_STARTED":
            self._conversation_count += 1
            self._suppress_pending_departure()
            return []
        if event.event_type == "MEETING_STARTED":
            self._meeting_count += 1
            self._suppress_pending_departure()
            return []
        if event.event_type == "CONVERSATION_ENDED":
            self._conversation_count = max(0, self._conversation_count - 1)
            return []
        if event.event_type == "MEETING_ENDED":
            self._meeting_count = max(0, self._meeting_count - 1)
            return []
        return []

    def _entered(self) -> list[Effect]:
        # Returning before the timeout continues the same presence episode.
        if self._present:
            return []
        if self._left_at is not None and not self._departure_confirmed:
            self._present = True
            self._left_at = None
            return []

        self._present = True
        self._left_at = None
        self._departure_confirmed = False
        self._greeted = False
        if self._greeted or self._blocked:
            return []
        self._greeted = True
        return [
            Effect("ROBOT_ACTION", "wave_hand", "new reception episode"),
            Effect("SPEECH", "欢迎光临", "new reception episode"),
        ]

    def _left(self, timestamp: float) -> list[Effect]:
        if not self._present:
            return []
        self._present = False
        self._left_at = timestamp
        self._departure_confirmed = False
        return []

    def _tick(self, timestamp: float) -> list[Effect]:
        if self._present or self._left_at is None or self._departure_confirmed:
            return []
        if timestamp - self._left_at < self._timeout:
            return []
        self._departure_confirmed = True
        if self._blocked:
            return []
        return [
            Effect("ROBOT_ACTION", "see_off", "absence timeout reached"),
            Effect("SPEECH", "谢谢光临", "absence timeout reached"),
        ]

    def _suppress_pending_departure(self) -> None:
        # A blocked period consumes a pending departure decision; it must not
        # be replayed as a delayed action when the block ends.
        if self._left_at is not None:
            self._departure_confirmed = True

    def snapshot(self) -> dict:
        """Return a detached diagnostic snapshot, safe for callers to mutate."""
        state = {
            "present": self._present,
            "greeted": self._greeted,
            "left_at": self._left_at,
            "departure_confirmed": self._departure_confirmed,
            "conversation_active": self._conversation_count > 0,
            "meeting_active": self._meeting_count > 0,
            "conversation_count": self._conversation_count,
            "meeting_count": self._meeting_count,
            "absence_timeout_s": self._timeout,
            "last_timestamp": self._last_timestamp,
        }
        return deepcopy(state)

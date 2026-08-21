"""Internal application state.

``RobotState`` is a frozen dataclass: every field is immutable, so an alias
returned by ``RobotApplication.snapshot()`` can never corrupt the live state.
Derived properties (``busy``, ``pending_departure``) are computed on the fly
instead of being stored, so they cannot drift out of sync with base fields.

All state lives in a single ``RobotState`` owned by one ``RobotApplication``
instance; there is no global mutable state anywhere in the package.
"""

from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class RobotState:
    """Everything the application needs to remember between events."""

    #: Whether someone is currently in the reception area.
    person_present: bool = False
    #: Identifier of the person currently present (if any).
    person_id: Optional[str] = None
    #: Whether the welcome was already issued for the current presence.
    welcomed: bool = False
    #: Whether a conversation is active (robot actions suppressed).
    conversation_active: bool = False
    #: Whether a meeting is active (robot actions suppressed).
    meeting_active: bool = False
    #: Timestamp of the most recent departure (None when nobody left).
    last_left_at: Optional[float] = None
    #: Whether the goodbye was already issued for the current departure.
    goodbye_sent: bool = False

    @property
    def busy(self) -> bool:
        """True while a conversation or meeting suppresses robot actions."""
        return self.conversation_active or self.meeting_active

    @property
    def pending_departure(self) -> bool:
        """True when someone has left and the goodbye has not been emitted."""
        return self.last_left_at is not None and not self.goodbye_sent

    def copy(self) -> "RobotState":
        """Return an independent copy (used by ``snapshot()``)."""
        return replace(self)
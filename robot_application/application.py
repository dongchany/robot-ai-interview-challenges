"""Public facade: the :class:`RobotApplication`.

A thin adapter over the pure :mod:`robot_application.engine`. It owns the one
piece of mutable state (the current ``State``) and delegates every event to the
engine, so the application itself contains no business logic.
"""

from typing import Any

from robot_application.engine import State, reduce
from robot_application.models import Effect, Event


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s
        self._state: State = State.initial()

    def handle_event(self, event: Event) -> list[Effect]:
        """Process one event and return only the effects it newly produces."""
        self._state, effects = reduce(self._state, event, self._absence_timeout_s)
        return effects

    def snapshot(self) -> dict[str, Any]:
        """Return a plain-copy view of the current internal state.

        Mutating the returned dict has no effect on internal state.
        """
        return self._state.to_dict()

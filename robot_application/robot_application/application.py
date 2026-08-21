"""Public application facade.

``RobotApplication`` owns the internal state, feeds every incoming event to
the pure rule functions and returns only the effects newly produced by that
event. It performs no side effects and does not depend on any hardware or
middleware (ROS 2, camera SDKs, voice SDKs, ...).
"""

from typing import List

from .models import Effect, Event
from .rules import ABSENCE_TIMEOUT_S, apply_event
from .state import RobotState


class RobotApplication:
    """Event-driven robot greeter application."""

    def __init__(self, absence_timeout_s: float = 10.0):
        if absence_timeout_s <= 0:
            raise ValueError("absence_timeout_s must be a positive number")
        self._absence_timeout_s = float(absence_timeout_s)
        self._state = RobotState()

    def handle_event(self, event: Event) -> List[Effect]:
        """Process one event and return only the newly produced effects.

        The method is pure with respect to the outside world: it only updates
        the internal state and returns a fresh list of effects.
        """
        effects, new_state = apply_event(event, self._state, self._absence_timeout_s)
        self._state = new_state
        return list(effects)

    def snapshot(self) -> RobotState:
        """Return an immutable copy of the current internal state.

        Because ``RobotState`` is frozen and ``copy()`` returns a fresh object,
        callers can never modify the application's live state through it.
        """
        return self._state.copy()
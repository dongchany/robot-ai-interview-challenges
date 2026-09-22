"""Pure business rules: ``event + state -> (effects, new_state)``.

This module contains no I/O, no hardware access and no global mutable state.
Every handler is a pure function: the same inputs always produce the same
outputs, which makes the whole rule set trivially unit-testable.

Design decisions (documented so reviewers can reason about them)
----------------------------------------------------------------
* A *new reception process* starts when someone enters while nobody is present
  and there is no pending departure. It issues ``wave_hand`` +
  ``welcome_guest`` unless a conversation or meeting is active.
* Actions suppressed by a conversation/meeting are **permanently dropped**
  (``结束后也不补发``): the state still records that they happened
  (``welcomed`` / ``goodbye_sent``) so they are never re-emitted later.
* The absence timer keeps running during conversations/meetings; suppression
  is evaluated only at the moment a goodbye would actually be emitted.
* The goodbye is due once, when ``timestamp - last_left_at >= absence_timeout_s``
  (the acceptance table t=5 -> t=15 confirms the >= boundary).
* Unknown event types are ignored defensively (no effect, no state change).
"""

from dataclasses import replace

from typing import Callable, Dict, List, Tuple

from .models import Effect, Event
from .state import RobotState

# Default absence timeout in seconds, used when the caller does not configure one.
ABSENCE_TIMEOUT_S = 10.0


def _handle_person_entered(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    """Someone entered the reception area."""
    del absence_timeout_s  # not needed by this handler
    if state.person_present:
        # Already present: duplicate entry (or a second visitor under the
        # single-visitor model) -> nothing to do.
        return [], state

    if state.pending_departure:
        # Returned before the goodbye was emitted (left < 10 s, or the goodbye
        # was suppressed): no goodbye, and no repeated welcome.
        return [], _start_presence(state, event.person_id)

    # A brand-new reception process.
    new_state = _start_presence(state, event.person_id)
    if state.busy:
        # Welcome is suppressed during conversation/meeting and never re-sent.
        return [], new_state

    effects = [
        Effect(
            effect_type="ROBOT_ACTION",
            value="wave_hand",
            reason="guest entered while idle",
        ),
        Effect(
            effect_type="SPEECH",
            value="welcome_guest",
            reason="guest entered while idle",
        ),
    ]
    return effects, new_state


def _start_presence(state: RobotState, person_id: object) -> RobotState:
    """Start a fresh presence: person present and already marked as welcomed."""
    return replace(
        state,
        person_present=True,
        person_id=person_id,
        welcomed=True,
        last_left_at=None,
        goodbye_sent=False,
    )


def _handle_person_left(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    """Someone left the reception area; the goodbye is deferred to a TICK."""
    del absence_timeout_s
    if not state.person_present:
        return [], state
    return [], replace(
        state,
        person_present=False,
        person_id=None,
        last_left_at=event.timestamp,
        goodbye_sent=False,
    )


def _set_conversation(
    event: Event, state: RobotState, absence_timeout_s: float, active: bool
) -> Tuple[List[Effect], RobotState]:
    del event, absence_timeout_s
    return [], replace(state, conversation_active=active)


def _handle_conversation_started(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    return _set_conversation(event, state, absence_timeout_s, active=True)


def _handle_conversation_ended(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    return _set_conversation(event, state, absence_timeout_s, active=False)


def _set_meeting(
    event: Event, state: RobotState, absence_timeout_s: float, active: bool
) -> Tuple[List[Effect], RobotState]:
    del event, absence_timeout_s
    return [], replace(state, meeting_active=active)


def _handle_meeting_started(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    return _set_meeting(event, state, absence_timeout_s, active=True)


def _handle_meeting_ended(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    return _set_meeting(event, state, absence_timeout_s, active=False)


def _handle_tick(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    """Periodic trigger: decide whether the goodbye is now due."""
    if not state.pending_departure:
        return [], state

    elapsed = event.timestamp - state.last_left_at
    if elapsed < absence_timeout_s:
        # Still within the grace period: do not say goodbye yet.
        return [], state

    # The timeout elapsed: the goodbye is due exactly once for this departure.
    new_state = replace(state, goodbye_sent=True)
    if state.busy:
        # Suppressed by an active conversation/meeting; never re-sent.
        return [], new_state

    return [
        Effect(
            effect_type="SPEECH",
            value="say_goodbye",
            reason="guest has been gone for the absence timeout",
        ),
    ], new_state


def _handle_unknown(
    event: Event, state: RobotState, absence_timeout_s: float
) -> Tuple[List[Effect], RobotState]:
    """Defensive fallback: unknown events are ignored without side effects."""
    del event, absence_timeout_s
    return [], state


# Event-type -> handler registry. Adding a new event type is a one-line change,
# which keeps RobotApplication thin and makes future extensions explicit.
_HANDLERS: Dict[str, Callable[[Event, RobotState, float], Tuple[List[Effect], RobotState]]] = {
    "PERSON_ENTERED": _handle_person_entered,
    "PERSON_LEFT": _handle_person_left,
    "CONVERSATION_STARTED": _handle_conversation_started,
    "CONVERSATION_ENDED": _handle_conversation_ended,
    "MEETING_STARTED": _handle_meeting_started,
    "MEETING_ENDED": _handle_meeting_ended,
    "TICK": _handle_tick,
}


def apply_event(
    event: Event,
    state: RobotState,
    absence_timeout_s: float = ABSENCE_TIMEOUT_S,
) -> Tuple[List[Effect], RobotState]:
    """Pure transition: return ``(effects, new_state)`` for one event.

    The input ``state`` is never mutated; the caller must use the returned
    ``new_state`` as the next state.
    """
    handler = _HANDLERS.get(event.event_type, _handle_unknown)
    return handler(event, state, absence_timeout_s)
"""Pure domain engine: state + state transitions.

This module owns the business logic and all state:

  * presence      -- who is in front of the robot and in which phase
  * person_id     -- the identity of the currently relevant person
  * conversation  -- whether a conversation is active
  * meeting       -- whether a meeting is active
  * left_at       -- the timestamp of a pending departure (farewell timer)

It is a pure function over an immutable ``State`` value: ``reduce`` takes a
state and an event and returns a new state plus the effects emitted by that
event only. No global mutable state, no I/O, no ROS 2 / hardware / camera
dependencies.
"""

from dataclasses import dataclass, replace
from typing import Optional

from robot_application.models import Effect, Event

# Effect types produced by this application.
ROBOT_ACTION = "ROBOT_ACTION"
SPEECH = "SPEECH"

# Presence phases.
IDLE = "idle"
PRESENT = "present"
DEPARTING = "departing"
GONE = "gone"


@dataclass(frozen=True)
class State:
    presence: str = IDLE
    person_id: Optional[str] = None
    conversation_active: bool = False
    meeting_active: bool = False
    left_at: Optional[float] = None

    @classmethod
    def initial(cls) -> "State":
        return cls()

    def to_dict(self) -> dict:
        """Return a plain copy so external mutation cannot affect internal state."""
        return {
            "presence": self.presence,
            "person_id": self.person_id,
            "conversation_active": self.conversation_active,
            "meeting_active": self.meeting_active,
            "left_at": self.left_at,
        }


def reduce(state: State, event: Event, absence_timeout_s: float) -> tuple[State, list[Effect]]:
    """Advance ``state`` by one ``event``; return (new_state, effects)."""
    t = event.event_type

    if t == "CONVERSATION_STARTED":
        return replace(state, conversation_active=True), []
    if t == "CONVERSATION_ENDED":
        return replace(state, conversation_active=False), []
    if t == "MEETING_STARTED":
        return replace(state, meeting_active=True), []
    if t == "MEETING_ENDED":
        return replace(state, meeting_active=False), []
    if t == "PERSON_ENTERED":
        return _on_enter(state, event)
    if t == "PERSON_LEFT":
        return _on_leave(state, event)
    if t == "TICK":
        return _on_tick(state, event, absence_timeout_s)

    # Unknown event type: pass through without changing state.
    return state, []


def _suppressed(state: State) -> bool:
    """Outputs are suppressed while a conversation or meeting is active (rule 3)."""
    return state.conversation_active or state.meeting_active


def _on_enter(state: State, event: Event) -> tuple[State, list[Effect]]:
    if state.presence == PRESENT:
        # Rule 2: same continuous presence -- never greet twice.
        return state, []

    if state.presence == DEPARTING:
        # Rule 5: returned before departure was confirmed -- no farewell,
        # no re-greet; it is still the same reception episode.
        return replace(state, presence=PRESENT, person_id=event.person_id, left_at=None), []

    # Rule 1 / Rule 6: fresh reception (idle, or gone after a confirmed
    # departure).
    new_state = replace(state, presence=PRESENT, person_id=event.person_id, left_at=None)
    if _suppressed(state):
        # Rule 3: greeting suppressed during conversation/meeting; never
        # backfilled afterwards.
        return new_state, []
    return new_state, [
        Effect(ROBOT_ACTION, "wave_hand", "person entered while idle"),
        Effect(SPEECH, "欢迎光临", "person entered while idle"),
    ]


def _on_leave(state: State, event: Event) -> tuple[State, list[Effect]]:
    if state.presence != PRESENT:
        # No one present to leave.
        return state, []
    # Rule 4: leaving itself emits nothing; farewell is driven by TICK.
    return replace(state, presence=DEPARTING, left_at=event.timestamp), []


def _on_tick(state: State, event: Event, absence_timeout_s: float) -> tuple[State, list[Effect]]:
    if state.presence != DEPARTING:
        # No pending departure.
        return state, []

    if state.left_at is None or (event.timestamp - state.left_at) < absence_timeout_s:
        # Not yet the timeout.
        return state, []

    # Rule 4: departure confirmed. Mark it done exactly once so it is never
    # re-sent (rule 4) and never backfilled (rule 3).
    new_state = replace(state, presence=GONE, person_id=None, left_at=None)
    if _suppressed(state):
        # Rule 3: farewell suppressed during conversation/meeting.
        return new_state, []
    return new_state, [
        Effect(SPEECH, "欢迎下次光临", "person absent for the timeout"),
    ]

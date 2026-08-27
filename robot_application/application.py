"""Event-driven reception application.

The application owns business state and decides which Effects should be
emitted.  It intentionally does not call ROS 2, camera, speech, or robot SDKs.

Processing order:
    Event -> state transition -> Effect opportunity -> suppression gate

Conversation/meeting suppression drops Effects only.  State transitions still
happen, and dropped Effects are never queued or replayed later.
"""

from . import constants as C
from .models import Effect, Event


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = absence_timeout_s
        self._reception_state = C.STATE_IDLE
        self._left_at = None
        self._conversation_active = False
        self._meeting_active = False

    def handle_event(self, event: Event) -> list[Effect]:
        """Apply one event and return only Effects created by that event."""
        opportunities = self._apply_transition(event)
        if self._suppressed():
            return []
        return opportunities

    def snapshot(self):
        """Return a detached, read-only-by-convention view of current state."""
        # A new dict is created on every call and all values are immutable
        # primitives, so caller mutation cannot affect internal state.
        return {
            C.SNAP_RECEPTION_STATE: self._reception_state,
            C.SNAP_LEFT_AT: self._left_at,
            C.SNAP_CONVERSATION_ACTIVE: self._conversation_active,
            C.SNAP_MEETING_ACTIVE: self._meeting_active,
        }

    def _suppressed(self) -> bool:
        return self._conversation_active or self._meeting_active

    def _apply_transition(self, event: Event) -> list[Effect]:
        event_type = event.event_type

        if event_type == C.EVENT_PERSON_ENTERED:
            return self._on_person_entered()
        if event_type == C.EVENT_PERSON_LEFT:
            return self._on_person_left(event)
        if event_type == C.EVENT_TICK:
            return self._on_tick(event)
        if event_type == C.EVENT_CONVERSATION_STARTED:
            self._conversation_active = True
            return []
        if event_type == C.EVENT_CONVERSATION_ENDED:
            self._conversation_active = False
            return []
        if event_type == C.EVENT_MEETING_STARTED:
            self._meeting_active = True
            return []
        if event_type == C.EVENT_MEETING_ENDED:
            self._meeting_active = False
            return []

        # Unknown event types are ignored because the prompt does not define an
        # error contract for them.
        return []

    def _on_person_entered(self) -> list[Effect]:
        if self._reception_state == C.STATE_IDLE:
            # IDLE -> PRESENT is the only transition that creates a welcome.
            # If the Effect is suppressed, the state still becomes PRESENT, so
            # the welcome cannot be replayed later in the same session.
            self._reception_state = C.STATE_PRESENT
            return [
                Effect(
                    effect_type=C.EFFECT_TYPE_ROBOT_ACTION,
                    value=C.WAVE_HAND,
                    reason=C.REASON_PERSON_ENTERED,
                ),
                Effect(
                    effect_type=C.EFFECT_TYPE_SPEECH,
                    value=C.WELCOME_SPEECH,
                    reason=C.REASON_PERSON_ENTERED,
                ),
            ]

        if self._reception_state == C.STATE_PRESENT:
            return []

        # LEFT_PENDING -> PRESENT: the person returned before a TICK confirmed
        # departure, so this remains the same reception session.
        self._reception_state = C.STATE_PRESENT
        self._left_at = None
        return []

    def _on_person_left(self, event: Event) -> list[Effect]:
        if self._reception_state == C.STATE_PRESENT:
            self._reception_state = C.STATE_LEFT_PENDING
            self._left_at = event.timestamp
        return []

    def _on_tick(self, event: Event) -> list[Effect]:
        if self._reception_state != C.STATE_LEFT_PENDING:
            return []
        if self._left_at is None:
            return []
        if event.timestamp - self._left_at < self._absence_timeout_s:
            return []

        # LEFT_PENDING -> IDLE is the only transition that creates a farewell;
        # after it occurs, repeated TICK events cannot create another one.
        self._reception_state = C.STATE_IDLE
        self._left_at = None
        return [
            Effect(
                effect_type=C.EFFECT_TYPE_SPEECH,
                value=C.FAREWELL_SPEECH,
                reason=C.REASON_PERSON_LEFT_TIMEOUT,
            )
        ]

from .models import Effect, Event


UNKNOWN_PERSON_ID = "__unknown_person__"


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self.absence_timeout_s = absence_timeout_s
        self.present_people = set()
        self.reception_active = False
        self.pending_absence_started_at = None
        self.conversation_active = False
        self.meeting_active = False
        self.farewell_sent = False

    def handle_event(self, event: Event) -> list[Effect]:
        if event.event_type == "CONVERSATION_STARTED":
            self.conversation_active = True
            return []
        if event.event_type == "CONVERSATION_ENDED":
            self.conversation_active = False
            return []
        if event.event_type == "MEETING_STARTED":
            self.meeting_active = True
            return []
        if event.event_type == "MEETING_ENDED":
            self.meeting_active = False
            return []

        if event.event_type == "PERSON_ENTERED":
            return self._handle_person_entered(event)
        if event.event_type == "PERSON_LEFT":
            return self._handle_person_left(event)
        if event.event_type == "TICK":
            return self._handle_tick(event)

        return []

    def snapshot(self):
        return {
            "absence_timeout_s": self.absence_timeout_s,
            "present_people": set(self.present_people),
            "reception_active": self.reception_active,
            "pending_absence_started_at": self.pending_absence_started_at,
            "conversation_active": self.conversation_active,
            "meeting_active": self.meeting_active,
            "farewell_sent": self.farewell_sent,
        }

    @property
    def _effects_suppressed(self) -> bool:
        return self.conversation_active or self.meeting_active

    def _person_id_for(self, event: Event) -> str:
        return event.person_id or UNKNOWN_PERSON_ID

    def _handle_person_entered(self, event: Event) -> list[Effect]:
        person_id = self._person_id_for(event)
        returning_before_absence_confirmed = self.pending_absence_started_at is not None

        self.present_people.add(person_id)
        if returning_before_absence_confirmed:
            self.pending_absence_started_at = None

        if self._effects_suppressed:
            if not self.reception_active:
                self.reception_active = True
            return []

        if not self.reception_active:
            self.reception_active = True
            self.farewell_sent = False
            return [
                Effect("ROBOT_ACTION", "wave_hand", "first_person_entered_while_idle"),
                Effect("SPEECH", "欢迎光临", "first_person_entered_while_idle"),
            ]

        return []

    def _handle_person_left(self, event: Event) -> list[Effect]:
        person_id = self._person_id_for(event)
        self.present_people.discard(person_id)

        if self._effects_suppressed:
            if not self.present_people:
                self.pending_absence_started_at = None
                self.reception_active = False
                self.farewell_sent = True
            return []

        if self.reception_active and not self.present_people:
            self.pending_absence_started_at = event.timestamp
            self.farewell_sent = False

        return []

    def _handle_tick(self, event: Event) -> list[Effect]:
        if self._effects_suppressed or self.pending_absence_started_at is None:
            return []

        absence_duration_s = event.timestamp - self.pending_absence_started_at
        if absence_duration_s < self.absence_timeout_s or self.farewell_sent:
            return []

        self.pending_absence_started_at = None
        self.reception_active = False
        self.farewell_sent = True
        return [Effect("SPEECH", "欢迎下次光临", "absence_confirmed")]

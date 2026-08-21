from __future__ import annotations

from robot_application.domain.activity import ActivityTracker
from robot_application.domain.presence import PresenceTracker
from robot_application.domain.reception import ReceptionTracker
from robot_application.effects import (
    ApplicationSnapshot,
    build_farewell_effects,
    build_greeting_effects,
)
from robot_application.models import Effect, Event


class RobotApplication:
    """Orchestrates domain trackers and produces effects for incoming events."""

    def __init__(self, absence_timeout_s: float = 10.0) -> None:
        self._absence_timeout_s = absence_timeout_s
        self._presence = PresenceTracker()
        self._activity = ActivityTracker()
        self._reception = ReceptionTracker()

    def handle_event(self, event: Event) -> list[Effect]:
        event_type = event.event_type

        if event_type == "CONVERSATION_STARTED":
            self._activity.on_conversation_started()
            return []

        if event_type == "CONVERSATION_ENDED":
            self._activity.on_conversation_ended()
            return []

        if event_type == "MEETING_STARTED":
            self._activity.on_meeting_started()
            return []

        if event_type == "MEETING_ENDED":
            self._activity.on_meeting_ended()
            return []

        if event_type == "PERSON_ENTERED":
            return self._handle_person_entered()

        if event_type == "PERSON_LEFT":
            self._presence.on_leave(event.timestamp)
            if self._activity.is_blocked and not self._reception.farewelled:
                self._reception.mark_farewelled()
            return []

        if event_type == "TICK":
            return self._handle_tick(event.timestamp)

        return []

    def snapshot(self) -> ApplicationSnapshot:
        presence = self._presence.snapshot()
        reception = self._reception.snapshot()
        activity = self._activity.snapshot()
        return ApplicationSnapshot(
            presence_present=presence.is_present,
            presence_left_at=presence.left_at,
            greeted=reception.greeted,
            farewelled=reception.farewelled,
            in_conversation=activity.in_conversation,
            in_meeting=activity.in_meeting,
            absence_timeout_s=self._absence_timeout_s,
        )

    def _handle_person_entered(self) -> list[Effect]:
        was_absent = not self._presence.is_present
        self._presence.on_enter()

        if was_absent and self._reception.farewelled:
            self._reception.reset_for_new_visit()

        if self._activity.is_blocked:
            if not self._reception.greeted:
                self._reception.mark_greeted()
            return []

        if self._reception.greeted:
            return []

        self._reception.mark_greeted()
        return build_greeting_effects()

    def _handle_tick(self, timestamp: float) -> list[Effect]:
        if self._activity.is_blocked:
            return []

        if self._presence.is_present:
            return []

        left_at = self._presence.left_at
        if left_at is None or self._reception.farewelled:
            return []

        if timestamp - left_at < self._absence_timeout_s:
            return []

        self._reception.mark_farewelled()
        return build_farewell_effects()

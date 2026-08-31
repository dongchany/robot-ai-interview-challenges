import dataclasses

import pytest

from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


def make_event(event_type: str, timestamp: float, person_id: str = "p1") -> Event:
    return Event(event_type=event_type, timestamp=timestamp, person_id=person_id)


def greeting_effects() -> list[Effect]:
    return [
        Effect("ROBOT_ACTION", "wave_hand", "person_entered_while_idle"),
        Effect("SPEECH", "欢迎光临", "person_entered_while_idle"),
    ]


def farewell_effects() -> list[Effect]:
    return [
        Effect("ROBOT_ACTION", "see_off", "person_absent_timeout"),
        Effect("SPEECH", "慢走，欢迎再次光临", "person_absent_timeout"),
    ]


class TestGreeting:
    def test_first_enter_produces_greeting(self):
        app = RobotApplication()
        effects = app.handle_event(make_event("PERSON_ENTERED", 0))
        assert effects == greeting_effects()

    def test_repeated_enter_during_same_presence_is_suppressed(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))
        effects = app.handle_event(make_event("PERSON_ENTERED", 1))
        assert effects == []


class TestConversationAndMeetingSuppression:
    def test_spec_example_trace(self):
        app = RobotApplication()
        timeline = [
            (0, "PERSON_ENTERED", greeting_effects()),
            (1, "PERSON_ENTERED", []),
            (2, "CONVERSATION_STARTED", []),
            (3, "PERSON_ENTERED", []),
            (4, "CONVERSATION_ENDED", []),
            (5, "PERSON_LEFT", []),
            (14, "TICK", []),
            (15, "TICK", farewell_effects()),
            (16, "TICK", []),
            (20, "PERSON_ENTERED", greeting_effects()),
        ]

        for timestamp, event_type, expected in timeline:
            effects = app.handle_event(make_event(event_type, timestamp))
            assert effects == expected, f"failed at t={timestamp} {event_type}"

    def test_meeting_suppresses_greeting_and_farewell(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))
        app.handle_event(make_event("MEETING_STARTED", 1))

        assert app.handle_event(make_event("PERSON_ENTERED", 2)) == []
        app.handle_event(make_event("PERSON_LEFT", 3))

        assert app.handle_event(make_event("TICK", 20)) == []
        app.handle_event(make_event("MEETING_ENDED", 21))

        assert app.handle_event(make_event("TICK", 22)) == []

    def test_no_compensation_after_conversation_ends(self):
        app = RobotApplication()
        app.handle_event(make_event("CONVERSATION_STARTED", 0))
        app.handle_event(make_event("PERSON_ENTERED", 1))
        app.handle_event(make_event("CONVERSATION_ENDED", 2))

        assert app.handle_event(make_event("PERSON_ENTERED", 3)) == []


class TestFarewellTiming:
    def test_farewell_after_ten_seconds_and_only_once(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))
        app.handle_event(make_event("PERSON_LEFT", 5))

        assert app.handle_event(make_event("TICK", 14)) == []
        assert app.handle_event(make_event("TICK", 15)) == farewell_effects()
        assert app.handle_event(make_event("TICK", 16)) == []

    def test_custom_absence_timeout(self):
        app = RobotApplication(absence_timeout_s=5.0)
        app.handle_event(make_event("PERSON_ENTERED", 0))
        app.handle_event(make_event("PERSON_LEFT", 10))

        assert app.handle_event(make_event("TICK", 14)) == []
        assert app.handle_event(make_event("TICK", 15)) == farewell_effects()


class TestBriefReturn:
    def test_brief_leave_does_not_farewell_or_re_greet(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))
        app.handle_event(make_event("PERSON_LEFT", 5))
        app.handle_event(make_event("PERSON_ENTERED", 12))

        assert app.handle_event(make_event("TICK", 20)) == []
        snapshot = app.snapshot()
        assert snapshot.presence_present is True
        assert snapshot.greeted is True
        assert snapshot.farewelled is False


class TestNewVisitAfterConfirmedDeparture:
    def test_re_enter_after_farewell_starts_new_reception(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))
        app.handle_event(make_event("PERSON_LEFT", 5))
        app.handle_event(make_event("TICK", 15))

        effects = app.handle_event(make_event("PERSON_ENTERED", 20))
        assert effects == greeting_effects()


class TestSnapshotIsolation:
    def test_snapshot_is_immutable_and_isolated(self):
        app = RobotApplication()
        app.handle_event(make_event("PERSON_ENTERED", 0))

        snapshot = app.snapshot()
        mutated = dataclasses.replace(snapshot, greeted=False, presence_present=False)

        current = app.snapshot()
        assert current.greeted is True
        assert current.presence_present is True
        assert mutated.greeted is False
        assert mutated.presence_present is False

import pytest
from robot_application.models import Event, Effect
from robot_application.application import RobotApplication


def make(event_type, timestamp, person_id=None):
    return Event(event_type=event_type, timestamp=float(timestamp), person_id=person_id)


class TestFirstGreeting:
    def test_greet_on_first_entry(self):
        app = RobotApplication()
        effects = app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        assert len(effects) == 2
        assert effects[0] == Effect("ROBOT_ACTION", "wave_hand", "person_entered")
        assert effects[1] == Effect("SPEECH", "欢迎光临", "person_entered")

    def test_no_repeat_greeting_same_session(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        effects = app.handle_event(make("PERSON_ENTERED", 1, "p1"))
        assert effects == []


class TestConversationSuppression:
    def test_no_greeting_during_conversation(self):
        app = RobotApplication()
        app.handle_event(make("CONVERSATION_STARTED", 0))
        effects = app.handle_event(make("PERSON_ENTERED", 1, "p1"))
        assert effects == []

    def test_no_farewell_during_meeting(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("MEETING_STARTED", 1))
        app.handle_event(make("PERSON_LEFT", 2, "p1"))
        effects = app.handle_event(make("TICK", 20))
        assert effects == []

    def test_no_greeting_after_conversation_ends_without_new_entry(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("CONVERSATION_STARTED", 2))
        app.handle_event(make("CONVERSATION_ENDED", 4))
        effects = app.handle_event(make("PERSON_LEFT", 5, "p1"))
        assert effects == []


class TestDepartureAndFarewell:
    def test_farewell_after_timeout(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        effects = app.handle_event(make("TICK", 15))
        assert len(effects) == 1
        assert effects[0] == Effect("SPEECH", "送客", "absence_timeout")

    def test_no_farewell_before_timeout(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        effects = app.handle_event(make("TICK", 14))
        assert effects == []

    def test_farewell_only_once(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        app.handle_event(make("TICK", 15))
        effects = app.handle_event(make("TICK", 16))
        assert effects == []


class TestShortAbsence:
    def test_no_farewell_if_return_within_timeout(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        app.handle_event(make("PERSON_ENTERED", 8, "p1"))
        effects = app.handle_event(make("TICK", 20))
        assert effects == []

    def test_no_repeat_greeting_after_short_absence(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        effects = app.handle_event(make("PERSON_ENTERED", 8, "p1"))
        assert effects == []


class TestNewSessionAfterFarewell:
    def test_greet_again_after_full_departure_cycle(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("PERSON_LEFT", 5, "p1"))
        app.handle_event(make("TICK", 15))
        effects = app.handle_event(make("PERSON_ENTERED", 20, "p1"))
        assert len(effects) == 2
        assert effects[0] == Effect("ROBOT_ACTION", "wave_hand", "person_entered")
        assert effects[1] == Effect("SPEECH", "欢迎光临", "person_entered")


class TestSnapshotIsolation:
    def test_snapshot_does_not_affect_internal_state(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        snap = app.snapshot()
        snap["present"].add("extra")
        internal = app.snapshot()
        assert "extra" not in internal["present"]

    def test_snapshot_returns_copy(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        snap1 = app.snapshot()
        snap2 = app.snapshot()
        snap1["present"].add("hack")
        assert "hack" not in snap2["present"]


class TestFullScenario:
    def test_spec_example(self):
        app = RobotApplication()
        assert app.handle_event(make("PERSON_ENTERED", 0, "p1")) == [
            Effect("ROBOT_ACTION", "wave_hand", "person_entered"),
            Effect("SPEECH", "欢迎光临", "person_entered"),
        ]
        assert app.handle_event(make("PERSON_ENTERED", 1, "p1")) == []
        assert app.handle_event(make("CONVERSATION_STARTED", 2)) == []
        assert app.handle_event(make("PERSON_ENTERED", 3, "p2")) == []
        assert app.handle_event(make("CONVERSATION_ENDED", 4)) == []
        assert app.handle_event(make("PERSON_LEFT", 5, "p1")) == []
        assert app.handle_event(make("TICK", 14)) == []
        assert app.handle_event(make("TICK", 15)) == [
            Effect("SPEECH", "送客", "absence_timeout"),
        ]
        assert app.handle_event(make("TICK", 16)) == []
        assert app.handle_event(make("PERSON_ENTERED", 20, "p3")) == [
            Effect("ROBOT_ACTION", "wave_hand", "person_entered"),
            Effect("SPEECH", "欢迎光临", "person_entered"),
        ]


class TestMultiplePeople:
    def test_different_person_during_conversation_not_tracked(self):
        app = RobotApplication()
        app.handle_event(make("PERSON_ENTERED", 0, "p1"))
        app.handle_event(make("CONVERSATION_STARTED", 1))
        effects = app.handle_event(make("PERSON_ENTERED", 2, "p2"))
        assert effects == []
        assert "p2" not in app.snapshot()["present"]

    def test_person_left_unknown_id(self):
        app = RobotApplication()
        effects = app.handle_event(make("PERSON_LEFT", 0, "unknown"))
        assert effects == []

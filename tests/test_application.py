import pytest

from robot_application import Event, RobotApplication


def event(event_type, timestamp, person_id="alice"):
    return Event(event_type, timestamp, person_id)


def values(effects):
    return [(effect.effect_type, effect.value) for effect in effects]


def test_reference_timeline():
    app = RobotApplication()
    outputs = [
        app.handle_event(event("PERSON_ENTERED", 0)),
        app.handle_event(event("PERSON_ENTERED", 1)),
        app.handle_event(event("CONVERSATION_STARTED", 2)),
        app.handle_event(event("PERSON_ENTERED", 3)),
        app.handle_event(event("CONVERSATION_ENDED", 4)),
        app.handle_event(event("PERSON_LEFT", 5)),
        app.handle_event(event("TICK", 14)),
        app.handle_event(event("TICK", 15)),
        app.handle_event(event("TICK", 16)),
        app.handle_event(event("PERSON_ENTERED", 20)),
    ]

    assert [values(output) for output in outputs] == [
        [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")],
        [], [], [], [], [], [],
        [("SPEECH", "送客")],
        [],
        [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")],
    ]


def test_first_entry_and_duplicate_entry():
    app = RobotApplication()
    assert values(app.handle_event(event("PERSON_ENTERED", 0))) == [
        ("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")
    ]
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert values(app.handle_event(event("PERSON_ENTERED", 2, "other"))) == [
        ("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")
    ]


def test_conversation_suppresses_entry_and_no_catch_up():
    app = RobotApplication()
    assert app.handle_event(event("CONVERSATION_STARTED", 0)) == []
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("CONVERSATION_ENDED", 2)) == []
    assert app.handle_event(event("PERSON_ENTERED", 3)) == []


def test_meeting_suppresses_entry_and_leave():
    app = RobotApplication()
    app.handle_event(event("MEETING_STARTED", 0))
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("PERSON_LEFT", 2)) == []
    assert app.handle_event(event("TICK", 12)) == []
    app.handle_event(event("MEETING_ENDED", 13))
    assert app.handle_event(event("TICK", 20)) == []


def test_leave_10_seconds_and_only_once():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 5))
    assert app.handle_event(event("TICK", 14)) == []
    assert values(app.handle_event(event("TICK", 15))) == [("SPEECH", "送客")]
    assert app.handle_event(event("TICK", 16)) == []


def test_short_leave_return_cancels_pending_farewell_and_greeting():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 5))
    assert app.handle_event(event("PERSON_ENTERED", 14.9)) == []
    assert app.handle_event(event("TICK", 30)) == []


def test_return_after_tick_confirmation_starts_new_reception():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    assert values(app.handle_event(event("TICK", 11))) == [("SPEECH", "送客")]
    assert values(app.handle_event(event("PERSON_ENTERED", 20))) == [
        ("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")
    ]


def test_leave_before_conversation_can_still_be_sent_after_conversation():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    app.handle_event(event("CONVERSATION_STARTED", 5))
    app.handle_event(event("CONVERSATION_ENDED", 6))
    assert values(app.handle_event(event("TICK", 11))) == [("SPEECH", "送客")]


def test_tick_during_conversation_confirms_without_catch_up():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    app.handle_event(event("CONVERSATION_STARTED", 5))
    assert app.handle_event(event("TICK", 11)) == []
    app.handle_event(event("CONVERSATION_ENDED", 12))
    assert app.handle_event(event("TICK", 20)) == []


def test_snapshot_isolated_from_internal_state():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    snapshot = app.snapshot()
    snapshot["conversation_active"] = True
    snapshot["people"]["alice"]["present"] = False
    snapshot["people"]["new"] = {"present": True}

    current = app.snapshot()
    assert current["conversation_active"] is False
    assert current["people"]["alice"]["present"] is True
    assert "new" not in current["people"]


def test_anonymous_person_id_is_supported():
    app = RobotApplication()
    assert len(app.handle_event(Event("PERSON_ENTERED", 0))) == 2
    assert app.handle_event(Event("PERSON_ENTERED", 1)) == []
    assert None in app.snapshot()["people"]


def test_invalid_event_and_timestamps_are_rejected():
    app = RobotApplication()
    with pytest.raises(ValueError):
        app.handle_event(event("UNKNOWN", 0))
    with pytest.raises(ValueError):
        app.handle_event(event("TICK", float("nan")))
    with pytest.raises(ValueError):
        RobotApplication(float("inf"))


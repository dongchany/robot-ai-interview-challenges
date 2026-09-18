from robot_application import Effect, Event, RobotApplication


def values(effects):
    return [(effect.effect_type, effect.value) for effect in effects]


def test_first_person_entered_waves_and_welcomes_once():
    app = RobotApplication()

    first_effects = app.handle_event(Event("PERSON_ENTERED", 0.0, "alice"))
    repeat_effects = app.handle_event(Event("PERSON_ENTERED", 1.0, "alice"))

    assert values(first_effects) == [
        ("ROBOT_ACTION", "wave_hand"),
        ("SPEECH", "欢迎光临"),
    ]
    assert repeat_effects == []


def test_conversation_suppresses_effects_and_does_not_backfill():
    app = RobotApplication()

    assert app.handle_event(Event("CONVERSATION_STARTED", 0.0)) == []
    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "alice")) == []
    assert app.handle_event(Event("PERSON_LEFT", 2.0, "alice")) == []
    assert app.handle_event(Event("TICK", 12.0)) == []
    assert app.handle_event(Event("CONVERSATION_ENDED", 13.0)) == []
    assert app.handle_event(Event("TICK", 14.0)) == []

    effects = app.handle_event(Event("PERSON_ENTERED", 20.0, "alice"))
    assert values(effects) == [
        ("ROBOT_ACTION", "wave_hand"),
        ("SPEECH", "欢迎光临"),
    ]


def test_meeting_suppresses_effects_and_does_not_backfill():
    app = RobotApplication()

    assert app.handle_event(Event("MEETING_STARTED", 0.0)) == []
    assert app.handle_event(Event("PERSON_ENTERED", 1.0, "alice")) == []
    assert app.handle_event(Event("PERSON_LEFT", 2.0, "alice")) == []
    assert app.handle_event(Event("TICK", 12.0)) == []
    assert app.handle_event(Event("MEETING_ENDED", 13.0)) == []
    assert app.handle_event(Event("TICK", 14.0)) == []


def test_absence_timeout_triggers_farewell_once():
    app = RobotApplication()

    app.handle_event(Event("PERSON_ENTERED", 0.0, "alice"))
    assert app.handle_event(Event("PERSON_LEFT", 5.0, "alice")) == []
    assert app.handle_event(Event("TICK", 14.9)) == []

    effects = app.handle_event(Event("TICK", 15.0))
    assert values(effects) == [("SPEECH", "欢迎下次光临")]
    assert app.handle_event(Event("TICK", 16.0)) == []


def test_short_absence_return_cancels_farewell_without_rewelcoming():
    app = RobotApplication()

    app.handle_event(Event("PERSON_ENTERED", 0.0, "alice"))
    assert app.handle_event(Event("PERSON_LEFT", 5.0, "alice")) == []
    assert app.handle_event(Event("PERSON_ENTERED", 9.0, "alice")) == []
    assert app.handle_event(Event("TICK", 20.0)) == []


def test_enter_after_confirmed_absence_starts_new_reception():
    app = RobotApplication()

    app.handle_event(Event("PERSON_ENTERED", 0.0, "alice"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "alice"))
    app.handle_event(Event("TICK", 15.0))

    effects = app.handle_event(Event("PERSON_ENTERED", 20.0, "alice"))

    assert values(effects) == [
        ("ROBOT_ACTION", "wave_hand"),
        ("SPEECH", "欢迎光临"),
    ]


def test_snapshot_returns_isolated_state():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "alice"))

    snapshot = app.snapshot()
    snapshot["present_people"].add("mallory")
    snapshot["conversation_active"] = True

    fresh_snapshot = app.snapshot()
    assert fresh_snapshot["present_people"] == {"alice"}
    assert fresh_snapshot["conversation_active"] is False


def test_required_example_sequence():
    app = RobotApplication()

    sequence = [
        (Event("PERSON_ENTERED", 0.0, "alice"), [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]),
        (Event("PERSON_ENTERED", 1.0, "alice"), []),
        (Event("CONVERSATION_STARTED", 2.0), []),
        (Event("PERSON_ENTERED", 3.0, "alice"), []),
        (Event("CONVERSATION_ENDED", 4.0), []),
        (Event("PERSON_LEFT", 5.0, "alice"), []),
        (Event("TICK", 14.0), []),
        (Event("TICK", 15.0), [("SPEECH", "欢迎下次光临")]),
        (Event("TICK", 16.0), []),
        (Event("PERSON_ENTERED", 20.0, "alice"), [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]),
    ]

    for event, expected in sequence:
        assert values(app.handle_event(event)) == expected

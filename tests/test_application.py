from robot_application import Effect, Event, RobotApplication


WELCOME_EFFECTS = [
    Effect("ROBOT_ACTION", "wave_hand", "welcome_person"),
    Effect("SPEECH", "欢迎光临", "welcome_person"),
]
FAREWELL_EFFECTS = [
    Effect("SPEECH", "欢迎下次光临", "person_absent_timeout")
]


def event(kind, timestamp, person_id="p1"):
    return Event(kind, timestamp, person_id)


def test_first_greeting_and_duplicate_entry():
    app = RobotApplication()
    assert app.handle_event(event("PERSON_ENTERED", 0)) == WELCOME_EFFECTS
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []


def test_conversation_and_meeting_suppress_without_replay():
    app = RobotApplication()
    assert app.handle_event(event("CONVERSATION_STARTED", 0)) == []
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("CONVERSATION_ENDED", 2)) == []
    assert app.handle_event(event("PERSON_LEFT", 3)) == []
    assert app.handle_event(event("MEETING_STARTED", 12)) == []
    assert app.handle_event(event("TICK", 13)) == []
    assert app.handle_event(event("MEETING_ENDED", 14)) == []
    assert app.handle_event(event("TICK", 15)) == []


def test_meeting_suppresses_entry_without_replay():
    app = RobotApplication()
    assert app.handle_event(event("MEETING_STARTED", 0)) == []
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("MEETING_ENDED", 2)) == []
    assert app.handle_event(event("TICK", 3)) == []


def test_suppressed_greeting_does_not_suppress_later_farewell():
    app = RobotApplication()
    app.handle_event(event("CONVERSATION_STARTED", 0))
    app.handle_event(event("PERSON_ENTERED", 1))
    app.handle_event(event("CONVERSATION_ENDED", 2))
    app.handle_event(event("PERSON_LEFT", 3))
    assert app.handle_event(event("TICK", 13)) == FAREWELL_EFFECTS


def test_farewell_at_timeout_and_only_once():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 5))
    assert app.handle_event(event("TICK", 14)) == []
    assert app.handle_event(event("TICK", 15)) == FAREWELL_EFFECTS
    assert app.handle_event(event("TICK", 16)) == []


def test_short_absence_return_does_not_greet_or_farewell():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 5))
    assert app.handle_event(event("PERSON_ENTERED", 9)) == []
    assert app.handle_event(event("TICK", 20)) == []


def test_completed_absence_allows_new_greeting():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    app.handle_event(event("TICK", 11))
    assert app.handle_event(event("PERSON_ENTERED", 20)) == WELCOME_EFFECTS


def test_exact_and_fractional_timeout_boundaries():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    assert app.handle_event(event("TICK", 10.999)) == []
    assert app.handle_event(event("TICK", 11.0)) == FAREWELL_EFFECTS

    later_app = RobotApplication()
    later_app.handle_event(event("PERSON_ENTERED", 20))
    later_app.handle_event(event("PERSON_LEFT", 21))
    assert later_app.handle_event(event("TICK", 31.001)) == FAREWELL_EFFECTS


def test_repeated_left_and_nested_activity_end_are_safe():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    assert app.handle_event(event("PERSON_LEFT", 1)) == []
    assert app.handle_event(event("PERSON_LEFT", 2)) == []
    app.handle_event(event("CONVERSATION_STARTED", 3))
    app.handle_event(event("CONVERSATION_STARTED", 4))
    app.handle_event(event("CONVERSATION_ENDED", 5))
    assert app.snapshot()["conversation_active"] is True
    app.handle_event(event("CONVERSATION_ENDED", 6))
    assert app.snapshot()["conversation_active"] is False


def test_overlapping_activity_and_multiple_people_are_independent():
    app = RobotApplication()
    assert app.handle_event(event("PERSON_ENTERED", 0, "p1")) == WELCOME_EFFECTS
    assert app.handle_event(event("PERSON_ENTERED", 1, "p2")) == WELCOME_EFFECTS
    app.handle_event(event("PERSON_LEFT", 2, "p1"))
    app.handle_event(event("CONVERSATION_STARTED", 3))
    app.handle_event(event("MEETING_STARTED", 4))
    app.handle_event(event("CONVERSATION_ENDED", 5))
    assert app.snapshot()["meeting_active"] is True
    assert app.handle_event(event("TICK", 12)) == []
    app.handle_event(event("MEETING_ENDED", 13))
    assert app.handle_event(event("TICK", 14)) == []
    assert app.snapshot()["people"]["p2"]["present"] is True


def test_reference_timeline():
    app = RobotApplication()
    assert app.handle_event(event("PERSON_ENTERED", 0)) == WELCOME_EFFECTS
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("CONVERSATION_STARTED", 2)) == []
    assert app.handle_event(event("PERSON_ENTERED", 3)) == []
    assert app.handle_event(event("CONVERSATION_ENDED", 4)) == []
    assert app.handle_event(event("PERSON_LEFT", 5)) == []
    assert app.handle_event(event("TICK", 14)) == []
    assert app.handle_event(event("TICK", 15)) == FAREWELL_EFFECTS
    assert app.handle_event(event("TICK", 16)) == []
    assert app.handle_event(event("PERSON_ENTERED", 20)) == WELCOME_EFFECTS


def test_snapshot_is_detached():
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    snapshot = app.snapshot()
    snapshot["people"]["p1"]["present"] = False
    snapshot["people"]["new"] = {"present": False}
    snapshot["conversation_depth"] = 99
    assert app.snapshot()["people"]["p1"]["present"] is True
    assert "new" not in app.snapshot()["people"]
    assert app.snapshot()["conversation_depth"] == 0


def test_snapshot_keeps_anonymous_and_literal_none_id_distinct():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0, None))
    app.handle_event(Event("PERSON_ENTERED", 1, "<none>"))
    assert set(app.snapshot()["people"]) == {None, "<none>"}

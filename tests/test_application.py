import pytest

from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


GREETING = [
    Effect("ROBOT_ACTION", "wave_hand", "greeting"),
    Effect("SPEECH", "欢迎光临", "greeting"),
]
FAREWELL = [
    Effect("ROBOT_ACTION", "wave_hand", "farewell"),
    Effect("SPEECH", "欢迎再次光临", "farewell"),
]


def event(event_type: str, timestamp: float, person_id: str | None = None) -> Event:
    return Event(event_type, timestamp, person_id)


def test_first_greeting_and_duplicate_entry() -> None:
    app = RobotApplication()

    assert app.handle_event(event("PERSON_ENTERED", 0, "guest-1")) == GREETING
    assert app.handle_event(event("PERSON_ENTERED", 1, "guest-1")) == []


def test_conversation_suppresses_greeting_without_replay() -> None:
    app = RobotApplication()

    assert app.handle_event(event("CONVERSATION_STARTED", 0)) == []
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("CONVERSATION_ENDED", 2)) == []
    assert app.handle_event(event("PERSON_ENTERED", 3)) == []


def test_meeting_suppresses_greeting_without_replay() -> None:
    app = RobotApplication()

    assert app.handle_event(event("MEETING_STARTED", 0)) == []
    assert app.handle_event(event("PERSON_ENTERED", 1)) == []
    assert app.handle_event(event("MEETING_ENDED", 2)) == []
    assert app.handle_event(event("PERSON_ENTERED", 3)) == []


def test_overlapping_busy_states_remain_suppressed_until_both_end() -> None:
    app = RobotApplication()

    app.handle_event(event("CONVERSATION_STARTED", 0))
    app.handle_event(event("MEETING_STARTED", 1))
    app.handle_event(event("CONVERSATION_ENDED", 2))

    assert app.handle_event(event("PERSON_ENTERED", 3)) == []
    assert app.handle_event(event("MEETING_ENDED", 4)) == []
    assert app.handle_event(event("PERSON_ENTERED", 5)) == []


def test_farewell_at_timeout_and_only_once() -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 5))

    assert app.handle_event(event("TICK", 14.999)) == []
    assert app.handle_event(event("TICK", 15)) == FAREWELL
    assert app.handle_event(event("TICK", 16)) == []


def test_duplicate_leave_does_not_reset_timer() -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))

    assert app.handle_event(event("PERSON_LEFT", 8)) == []
    assert app.handle_event(event("TICK", 11)) == FAREWELL


def test_short_absence_return_cancels_farewell_without_regreeting() -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))

    assert app.handle_event(event("TICK", 9)) == []
    assert app.handle_event(event("PERSON_ENTERED", 9.5)) == []
    assert app.handle_event(event("TICK", 20)) == []


def test_new_entry_after_confirmed_departure_starts_new_reception() -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    assert app.handle_event(event("TICK", 11)) == FAREWELL

    assert app.handle_event(event("PERSON_ENTERED", 12)) == GREETING


@pytest.mark.parametrize("busy_event,end_event", [
    ("CONVERSATION_STARTED", "CONVERSATION_ENDED"),
    ("MEETING_STARTED", "MEETING_ENDED"),
])
def test_busy_state_suppresses_due_farewell_without_replay(
    busy_event: str, end_event: str
) -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))
    app.handle_event(event(busy_event, 2))

    assert app.handle_event(event("TICK", 11)) == []
    assert app.handle_event(event(end_event, 12)) == []
    assert app.handle_event(event("TICK", 13)) == []
    assert app.handle_event(event("PERSON_ENTERED", 14)) == GREETING


def test_required_timeline() -> None:
    app = RobotApplication()
    timeline = [
        (event("PERSON_ENTERED", 0), GREETING),
        (event("PERSON_ENTERED", 1), []),
        (event("CONVERSATION_STARTED", 2), []),
        (event("PERSON_ENTERED", 3), []),
        (event("CONVERSATION_ENDED", 4), []),
        (event("PERSON_LEFT", 5), []),
        (event("TICK", 14), []),
        (event("TICK", 15), FAREWELL),
        (event("TICK", 16), []),
        (event("PERSON_ENTERED", 20), GREETING),
    ]

    for input_event, expected in timeline:
        assert app.handle_event(input_event) == expected


def test_snapshot_is_isolated_from_external_changes() -> None:
    app = RobotApplication()
    app.handle_event(event("PERSON_ENTERED", 0))
    app.handle_event(event("PERSON_LEFT", 1))

    external = app.snapshot()
    external["person_present"] = True
    external["greeted"] = False
    external["left_at"] = 999
    external["absence_timeout_s"] = 999

    actual = app.snapshot()
    assert actual["person_present"] is False
    assert actual["greeted"] is True
    assert actual["left_at"] == 1
    assert actual["absence_timeout_s"] == 10
    assert app.handle_event(event("TICK", 11)) == FAREWELL


def test_instances_do_not_share_mutable_state() -> None:
    first = RobotApplication()
    second = RobotApplication()

    assert first.handle_event(event("PERSON_ENTERED", 0)) == GREETING
    assert second.snapshot()["person_present"] is False
    assert second.handle_event(event("PERSON_ENTERED", 0)) == GREETING


def test_irrelevant_tick_produces_no_effect() -> None:
    assert RobotApplication().handle_event(event("TICK", 100)) == []


def test_invalid_timeout_and_event_are_rejected() -> None:
    with pytest.raises(ValueError):
        RobotApplication(-1)
    with pytest.raises(ValueError):
        RobotApplication().handle_event(event("UNKNOWN", 0))
    with pytest.raises(ValueError):
        RobotApplication().handle_event(event("TICK", float("nan")))

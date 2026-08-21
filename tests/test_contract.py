"""Black-box contract tests for the public application interface.

Expected event/effect values are written from the prompt (or explicitly
identified implementation assumptions), rather than imported from the
implementation's constants module.
"""

from robot_application.application import RobotApplication
from robot_application.models import Event


def _event(event_type: str, timestamp: float, person_id=None) -> Event:
    return Event(event_type=event_type, timestamp=float(timestamp), person_id=person_id)


def _enter(t, pid=None):
    return _event("PERSON_ENTERED", t, pid)


def _left(t, pid=None):
    return _event("PERSON_LEFT", t, pid)


def _tick(t):
    return _event("TICK", t)


def _conv_start(t):
    return _event("CONVERSATION_STARTED", t)


def _conv_end(t):
    return _event("CONVERSATION_ENDED", t)


def _meet_start(t):
    return _event("MEETING_STARTED", t)


def _meet_end(t):
    return _event("MEETING_ENDED", t)


def _pairs(effects):
    return [(effect.effect_type, effect.value) for effect in effects]


def _assert_welcome(effects):
    assert sorted(_pairs(effects)) == sorted(
        [
            ("ROBOT_ACTION", "wave_hand"),
            ("SPEECH", "欢迎光临"),
        ]
    )
    assert all(effect.reason for effect in effects)


def _assert_farewell(effects):
    # The prompt says "farewell" but does not define its concrete Effect
    # encoding. This implementation assumption is documented in REPORT.md.
    assert _pairs(effects) == [("SPEECH", "欢迎下次光临")]
    assert effects[0].reason


def test_t01_first_enter_welcomes_once():
    app = RobotApplication()
    _assert_welcome(app.handle_event(_enter(0)))
    assert app.snapshot()["reception_state"] == "PRESENT"


def test_t02_repeated_enter_is_deduplicated():
    app = RobotApplication()
    app.handle_event(_enter(0))
    assert app.handle_event(_enter(1)) == []


def test_t03_conversation_suppresses_welcome_without_replay():
    app = RobotApplication()
    assert app.handle_event(_conv_start(0)) == []
    assert app.handle_event(_enter(1)) == []
    assert app.snapshot()["reception_state"] == "PRESENT"
    assert app.handle_event(_conv_end(2)) == []
    assert app.handle_event(_enter(3)) == []
    assert app.snapshot()["conversation_active"] is False


def test_t04_meeting_suppresses_welcome_without_replay():
    app = RobotApplication()
    assert app.handle_event(_meet_start(0)) == []
    assert app.handle_event(_enter(1)) == []
    assert app.snapshot()["reception_state"] == "PRESENT"
    assert app.handle_event(_meet_end(2)) == []
    assert app.handle_event(_enter(3)) == []
    assert app.snapshot()["meeting_active"] is False


def test_t05_person_left_does_not_farewell_immediately():
    app = RobotApplication()
    app.handle_event(_enter(0))
    assert app.handle_event(_left(5)) == []
    snapshot = app.snapshot()
    assert snapshot["reception_state"] == "LEFT_PENDING"
    assert snapshot["left_at"] == 5.0


def test_t06_tick_before_timeout_does_nothing():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    assert app.handle_event(_tick(14)) == []


def test_t07_tick_at_exact_timeout_farewells():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    _assert_farewell(app.handle_event(_tick(15)))


def test_t08_farewell_is_emitted_only_once():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    _assert_farewell(app.handle_event(_tick(15)))
    assert app.handle_event(_tick(16)) == []
    assert app.handle_event(_tick(17)) == []


def test_t09_short_leave_and_return_stays_same_session():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    assert app.handle_event(_enter(8)) == []
    snapshot = app.snapshot()
    assert snapshot["reception_state"] == "PRESENT"
    assert snapshot["left_at"] is None
    assert app.handle_event(_tick(20)) == []


def test_t10_confirmed_departure_then_enter_is_new_session():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    _assert_farewell(app.handle_event(_tick(15)))
    _assert_welcome(app.handle_event(_enter(20)))


def test_t11_snapshot_isolation():
    app = RobotApplication()
    app.handle_event(_enter(0))

    snapshot = app.snapshot()
    snapshot["reception_state"] = "IDLE"
    snapshot["left_at"] = 999.0
    snapshot["conversation_active"] = True
    snapshot["meeting_active"] = True

    fresh = app.snapshot()
    assert fresh == {
        "reception_state": "PRESENT",
        "left_at": None,
        "conversation_active": False,
        "meeting_active": False,
    }
    assert app.handle_event(_enter(1)) == []


def test_t12_official_timeline():
    app = RobotApplication()
    _assert_welcome(app.handle_event(_enter(0)))
    assert app.handle_event(_enter(1)) == []
    assert app.handle_event(_conv_start(2)) == []
    assert app.handle_event(_enter(3)) == []
    assert app.handle_event(_conv_end(4)) == []
    assert app.handle_event(_left(5)) == []
    assert app.handle_event(_tick(14)) == []
    _assert_farewell(app.handle_event(_tick(15)))
    assert app.handle_event(_tick(16)) == []
    _assert_welcome(app.handle_event(_enter(20)))


def test_t13_farewell_suppressed_but_session_still_ends():
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    app.handle_event(_conv_start(6))

    assert app.handle_event(_tick(15)) == []
    assert app.snapshot()["reception_state"] == "IDLE"
    assert app.handle_event(_conv_end(16)) == []
    _assert_welcome(app.handle_event(_enter(20)))


def test_t14_return_after_timeout_without_tick_is_same_session():
    # Assumption: the prompt makes departure confirmation TICK-driven. Without
    # an intervening TICK, no confirmed-departure transition has occurred.
    app = RobotApplication()
    app.handle_event(_enter(0))
    app.handle_event(_left(5))
    assert app.handle_event(_enter(20)) == []
    assert app.snapshot()["reception_state"] == "PRESENT"


def test_t15_custom_absence_timeout_is_respected():
    app = RobotApplication(absence_timeout_s=2.5)
    app.handle_event(_enter(0))
    app.handle_event(_left(1))
    assert app.handle_event(_tick(3.49)) == []
    _assert_farewell(app.handle_event(_tick(3.5)))


def test_t16_overlapping_suppression_flags_are_independent():
    app = RobotApplication()
    assert app.handle_event(_conv_start(0)) == []
    assert app.handle_event(_meet_start(0.5)) == []
    assert app.handle_event(_enter(1)) == []

    # Ending conversation must not clear the still-active meeting suppression.
    assert app.handle_event(_conv_end(2)) == []
    snapshot = app.snapshot()
    assert snapshot["conversation_active"] is False
    assert snapshot["meeting_active"] is True

    app.handle_event(_left(3))
    assert app.handle_event(_tick(13)) == []
    assert app.snapshot()["reception_state"] == "IDLE"

    # Ending the meeting does not replay the dropped farewell.
    assert app.handle_event(_meet_end(14)) == []
    _assert_welcome(app.handle_event(_enter(15)))

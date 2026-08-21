"""Tests for the robot reception application.

Covers every business rule in ROBOT_AI_APPLICATION_ENGINEER_ROUND1.md plus the
exact truth table given in the spec.
"""

from robot_application.application import RobotApplication
from robot_application.models import Event


def enter(t, person_id="p1"):
    return Event("PERSON_ENTERED", t, person_id)


def leave(t, person_id="p1"):
    return Event("PERSON_LEFT", t, person_id)


def tick(t):
    return Event("TICK", t)


def effect_values(effects):
    return [(e.effect_type, e.value) for e in effects]


WELCOME = [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]
FAREWELL = [("SPEECH", "欢迎下次光临")]


def make_app(timeout=10.0):
    return RobotApplication(absence_timeout_s=timeout)


# --- Rule 1 & 2: first entry greets, duplicate entry does not ---

def test_first_entry_greets():
    app = make_app()
    assert effect_values(app.handle_event(enter(0.0))) == WELCOME


def test_duplicate_entry_does_not_greet_again():
    app = make_app()
    app.handle_event(enter(0.0))
    assert app.handle_event(enter(1.0)) == []


# --- Rule 3: conversation and meeting suppress outputs ---

def test_conversation_suppresses_greeting():
    app = make_app()
    app.handle_event(enter(0.0))
    assert app.handle_event(Event("CONVERSATION_STARTED", 2.0)) == []
    assert app.handle_event(enter(3.0)) == []
    assert app.handle_event(Event("CONVERSATION_ENDED", 4.0)) == []


def test_meeting_suppresses_greeting():
    app = make_app()
    app.handle_event(enter(0.0))
    assert app.handle_event(Event("MEETING_STARTED", 2.0)) == []
    assert app.handle_event(enter(3.0)) == []
    assert app.handle_event(Event("MEETING_ENDED", 4.0)) == []


# --- Rule 4: farewell after 10s, exactly once, triggered by TICK ---

def test_farewell_after_10s_and_only_once():
    app = make_app()
    app.handle_event(enter(0.0))
    assert app.handle_event(leave(5.0)) == []
    assert app.handle_event(tick(14.0)) == []           # 9s elapsed
    assert effect_values(app.handle_event(tick(15.0))) == FAREWELL
    assert app.handle_event(tick(16.0)) == []


# --- Rule 5: brief leave then return, no farewell and no re-greet ---

def test_brief_leave_then_return_no_farewell_no_regreet():
    app = make_app()
    app.handle_event(enter(0.0))
    app.handle_event(leave(5.0))
    assert app.handle_event(tick(8.0)) == []            # 3s elapsed
    assert app.handle_event(enter(9.0)) == []           # returned within 10s
    assert app.handle_event(tick(20.0)) == []           # still present, no farewell


# --- Rule 6: after confirmed departure, re-entry is a new reception ---

def test_full_departure_then_reenter_greets_again():
    app = make_app()
    app.handle_event(enter(0.0))
    app.handle_event(leave(5.0))
    app.handle_event(tick(15.0))                        # farewell confirmed
    assert effect_values(app.handle_event(enter(20.0))) == WELCOME


# --- snapshot() isolation ---

def test_snapshot_isolation():
    app = make_app()
    app.handle_event(enter(0.0))
    snap = app.snapshot()
    snap["presence"] = "hacked"
    snap["person_id"] = "attacker"
    snap["conversation_active"] = True
    fresh = app.snapshot()
    assert fresh["presence"] == "present"
    assert fresh["person_id"] == "p1"
    assert fresh["conversation_active"] is False


def test_snapshot_reflects_state():
    app = make_app()
    app.handle_event(enter(0.0))
    app.handle_event(leave(5.0))
    snap = app.snapshot()
    assert snap["presence"] == "departing"
    assert snap["left_at"] == 5.0


# --- no global mutable state: instances are independent ---

def test_instances_are_independent():
    a = make_app()
    b = make_app()
    a.handle_event(enter(0.0))
    assert effect_values(b.handle_event(enter(0.0))) == WELCOME


# --- edge cases: events with no person present ---

def test_leave_without_person_is_noop():
    app = make_app()
    assert app.handle_event(leave(0.0)) == []


def test_tick_when_idle_is_noop():
    app = make_app()
    assert app.handle_event(tick(0.0)) == []


# --- the exact truth table from the spec ---

def test_full_truth_table():
    app = make_app()
    sequence = [
        (enter(0.0), WELCOME),
        (enter(1.0), []),
        (Event("CONVERSATION_STARTED", 2.0), []),
        (enter(3.0), []),
        (Event("CONVERSATION_ENDED", 4.0), []),
        (leave(5.0), []),
        (tick(14.0), []),
        (tick(15.0), FAREWELL),
        (tick(16.0), []),
        (enter(20.0), WELCOME),
    ]
    for event, expected in sequence:
        assert effect_values(app.handle_event(event)) == expected

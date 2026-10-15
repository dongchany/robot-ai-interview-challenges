# tests/test_robot_app.py
import copy
import pytest
from robot_application.models import Event, Effect
from robot_application.application import RobotApplication


def test_sample_timeline():
    app = RobotApplication(absence_timeout_s=10.0)
    pid = "p1"
    timeline = [
        (0.0, "PERSON_ENTERED", pid),
        (1.0, "PERSON_ENTERED", pid),
        (2.0, "CONVERSATION_STARTED", None),
        (3.0, "PERSON_ENTERED", pid),
        (4.0, "CONVERSATION_ENDED", None),
        (5.0, "PERSON_LEFT", pid),
        (14.0, "TICK", None),
        (15.0, "TICK", None),
        (16.0, "TICK", None),
        (20.0, "PERSON_ENTERED", pid),
    ]
    out_effects = []
    for ts, typ, p in timeline:
        ev = Event(event_type=typ, timestamp=ts, person_id=p)
        eff = app.handle_event(ev)
        out_effects.extend(eff)

    assert len(out_effects) == 3
    assert out_effects[0].effect_type == "wave_hand"
    assert out_effects[1].effect_type == "say_farewell"
    assert out_effects[2].effect_type == "wave_hand"


def test_greet_only_once_same_presence():
    app = RobotApplication()
    pid = "p1"
    e1 = Event("PERSON_ENTERED", 1.0, person_id=pid)
    e2 = Event("PERSON_ENTERED", 2.0, person_id=pid)
    eff1 = app.handle_event(e1)
    eff2 = app.handle_event(e2)
    assert len(eff1) == 1
    assert len(eff2) == 0


def test_suppress_during_conversation():
    app = RobotApplication()
    pid = "p1"
    app.handle_event(Event("CONVERSATION_STARTED", 1.0, None))
    eff = app.handle_event(Event("PERSON_ENTERED", 2.0, pid))
    assert len(eff) == 0


def test_suppress_during_meeting():
    app = RobotApplication()
    pid = "p1"
    app.handle_event(Event("MEETING_STARTED", 1.0, None))
    eff = app.handle_event(Event("PERSON_ENTERED", 2.0, pid))
    assert len(eff) == 0


def test_farewell_only_once_after_timeout():
    app = RobotApplication(absence_timeout_s=10)
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED", 0, pid))
    app.handle_event(Event("PERSON_LEFT", 1.0, pid))
    t14 = app.handle_event(Event("TICK", 14.0, None))
    t15 = app.handle_event(Event("TICK",15.0, None))
    t16 = app.handle_event(Event("TICK",16.0, None))
    assert len(t14) == 0
    assert len(t15) ==1
    assert len(t16) ==0


def test_short_leave_no_farewell():
    app = RobotApplication(10.0)
    pid = "p1"
    app.handle_event(Event("PERSON_ENTERED",0,pid))
    app.handle_event(Event("PERSON_LEFT", 1.0, pid))
    eff_back = app.handle_event(Event("PERSON_ENTERED",6.0,pid))
    assert len(eff_back) ==0
    tick_eff = app.handle_event(Event("TICK",20, None))
    assert len(tick_eff)==0


def test_after_farewell_reenter_new_greet():
    app = RobotApplication(10)
    pid="p1"
    app.handle_event(Event("PERSON_ENTERED",0,pid))
    app.handle_event(Event("PERSON_LEFT", 1, pid))
    app.handle_event(Event("TICK",12, None))
    eff_reenter = app.handle_event(Event("PERSON_ENTERED", 20, pid))
    assert len(eff_reenter) == 1


def test_snapshot_isolation():
    app = RobotApplication()
    snap = app.snapshot()
    snap["conversation_count"] = 999
    assert app.snapshot()["conversation_count"] ==0

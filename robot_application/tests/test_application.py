"""Behavioural tests for the robot greeter application.

The suite mirrors the acceptance table from the brief plus every required
edge case: conversation/meeting suppression (and no retroactive re-send),
the 10-second goodbye with exactly-once semantics, short return handling,
the full welcome -> goodbye -> re-welcome cycle, snapshot() isolation,
custom absence timeout and defensive behaviour.
"""

import dataclasses

import pytest

from robot_application.application import RobotApplication
from robot_application.models import Effect, Event


def make_event(event_type: str, timestamp: float, person_id: str = "guest-1") -> Event:
    return Event(event_type=event_type, timestamp=float(timestamp), person_id=person_id)


def values(effects):
    return [effect.value for effect in effects]


# 1. First entry: wave + welcome ---------------------------------------------

def test_first_entry_welcomes_guest():
    app = RobotApplication()
    effects = app.handle_event(make_event("PERSON_ENTERED", 0.0))
    assert values(effects) == ["wave_hand", "welcome_guest"]


def test_welcome_effect_structure():
    app = RobotApplication()
    effects = app.handle_event(make_event("PERSON_ENTERED", 0.0))
    wave, welcome = effects
    assert (wave.effect_type, wave.value) == ("ROBOT_ACTION", "wave_hand")
    assert (welcome.effect_type, welcome.value) == ("SPEECH", "welcome_guest")
    assert wave.reason and welcome.reason


# 2. Duplicate entry: no output ----------------------------------------------

def test_duplicate_entry_no_output():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    assert app.handle_event(make_event("PERSON_ENTERED", 1.0)) == []


# 3. Conversation / meeting suppression --------------------------------------

def test_conversation_suppresses_welcome_and_never_resends():
    app = RobotApplication()
    app.handle_event(make_event("CONVERSATION_STARTED", 0.0))
    assert app.handle_event(make_event("PERSON_ENTERED", 1.0)) == []
    app.handle_event(make_event("CONVERSATION_ENDED", 2.0))
    # No retroactive welcome after the conversation ends.
    assert app.handle_event(make_event("PERSON_ENTERED", 3.0)) == []


def test_meeting_suppresses_welcome_and_never_resends():
    app = RobotApplication()
    app.handle_event(make_event("MEETING_STARTED", 0.0))
    assert app.handle_event(make_event("PERSON_ENTERED", 1.0)) == []
    app.handle_event(make_event("MEETING_ENDED", 2.0))
    assert app.handle_event(make_event("PERSON_ENTERED", 3.0)) == []


def test_conversation_suppresses_goodbye_and_never_resends():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("PERSON_LEFT", 1.0))
    app.handle_event(make_event("CONVERSATION_STARTED", 5.0))
    # The 10 s timeout elapses while a conversation is active: suppressed.
    assert app.handle_event(make_event("TICK", 11.0)) == []
    app.handle_event(make_event("CONVERSATION_ENDED", 12.0))
    # Never re-sent afterwards.
    assert app.handle_event(make_event("TICK", 20.0)) == []


def test_goodbye_after_meeting_ends():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("MEETING_STARTED", 1.0))
    app.handle_event(make_event("PERSON_LEFT", 2.0))
    app.handle_event(make_event("MEETING_ENDED", 8.0))
    assert app.handle_event(make_event("TICK", 11.0)) == []  # 9 s
    assert values(app.handle_event(make_event("TICK", 12.0))) == ["say_goodbye"]  # 10 s


# 4. Goodbye: exactly once, only after 10 seconds ----------------------------

def test_goodbye_exactly_once_after_10_seconds():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("PERSON_LEFT", 5.0))
    assert app.handle_event(make_event("TICK", 14.0)) == []  # 9 s
    assert values(app.handle_event(make_event("TICK", 15.0))) == ["say_goodbye"]  # 10 s
    assert app.handle_event(make_event("TICK", 16.0)) == []  # once only


def test_no_goodbye_before_10_seconds():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("PERSON_LEFT", 1.0))
    assert app.handle_event(make_event("TICK", 6.0)) == []


def test_tick_while_present_does_nothing():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    assert app.handle_event(make_event("TICK", 5.0)) == []


# 5. Short return: no goodbye, no repeated welcome ---------------------------

def test_short_return_no_goodbye_no_welcome():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("PERSON_LEFT", 5.0))
    assert app.handle_event(make_event("TICK", 10.0)) == []  # only 5 s
    assert app.handle_event(make_event("PERSON_ENTERED", 12.0)) == []  # no welcome
    # The cancelled departure must never produce a goodbye later.
    assert app.handle_event(make_event("TICK", 30.0)) == []


# 6. Full cycle: enter -> talk -> leave -> goodbye -> re-enter ----------------

def test_full_cycle_welcomes_again_after_goodbye():
    app = RobotApplication()
    assert values(app.handle_event(make_event("PERSON_ENTERED", 0.0))) == [
        "wave_hand", "welcome_guest",
    ]
    app.handle_event(make_event("CONVERSATION_STARTED", 1.0))
    app.handle_event(make_event("CONVERSATION_ENDED", 2.0))
    app.handle_event(make_event("PERSON_LEFT", 3.0))
    assert values(app.handle_event(make_event("TICK", 13.0))) == ["say_goodbye"]
    assert values(app.handle_event(make_event("PERSON_ENTERED", 20.0))) == [
        "wave_hand", "welcome_guest",
    ]


# 7. Acceptance table from the brief -----------------------------------------

def test_acceptance_table():
    app = RobotApplication()
    scenario = [
        (0.0, "PERSON_ENTERED", ["wave_hand", "welcome_guest"]),
        (1.0, "PERSON_ENTERED", []),
        (2.0, "CONVERSATION_STARTED", []),
        (3.0, "PERSON_ENTERED", []),
        (4.0, "CONVERSATION_ENDED", []),
        (5.0, "PERSON_LEFT", []),
        (14.0, "TICK", []),
        (15.0, "TICK", ["say_goodbye"]),
        (16.0, "TICK", []),
        (20.0, "PERSON_ENTERED", ["wave_hand", "welcome_guest"]),
    ]
    for timestamp, event_type, expected in scenario:
        effects = app.handle_event(make_event(event_type, timestamp))
        assert values(effects) == expected, f"t={timestamp} {event_type}: {values(effects)}"


# 8. snapshot() isolation ----------------------------------------------------

def test_snapshot_is_frozen_and_detached():
    app = RobotApplication()
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    snap = app.snapshot()
    assert snap.person_present is True
    # Frozen dataclass: direct assignment must fail.
    with pytest.raises(dataclasses.FrozenInstanceError):
        snap.person_present = False
    # A copy produced by the caller cannot affect the live state.
    mutated = dataclasses.replace(snap, person_present=False)
    assert mutated.person_present is False
    assert app.snapshot().person_present is True
    # Every call returns a fresh object, not the internal one.
    assert app.snapshot() is not snap


def test_snapshot_reflects_current_state():
    app = RobotApplication()
    assert app.snapshot().person_present is False
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    assert app.snapshot().person_present is True
    app.handle_event(make_event("PERSON_LEFT", 1.0))
    snap = app.snapshot()
    assert snap.person_present is False
    assert snap.last_left_at == 1.0
    assert snap.goodbye_sent is False


# 9. Public interface & configuration ----------------------------------------

def test_public_import_paths():
    from robot_application.application import RobotApplication as RA
    from robot_application.models import Effect as E
    from robot_application.models import Event as Ev
    assert RA is RobotApplication and E is Effect and Ev is Event


def test_custom_absence_timeout():
    app = RobotApplication(absence_timeout_s=5.0)
    app.handle_event(make_event("PERSON_ENTERED", 0.0))
    app.handle_event(make_event("PERSON_LEFT", 1.0))
    assert app.handle_event(make_event("TICK", 5.0)) == []  # 4 s
    assert values(app.handle_event(make_event("TICK", 6.0))) == ["say_goodbye"]  # 5 s


def test_invalid_timeout_rejected():
    with pytest.raises(ValueError):
        RobotApplication(absence_timeout_s=0)
    with pytest.raises(ValueError):
        RobotApplication(absence_timeout_s=-1)


# 10. Defensive behaviour ----------------------------------------------------

def test_unknown_event_ignored():
    app = RobotApplication()
    assert app.handle_event(make_event("UNKNOWN_EVENT", 0.0)) == []
    assert values(app.handle_event(make_event("PERSON_ENTERED", 1.0))) == [
        "wave_hand", "welcome_guest",
    ]


def test_person_left_when_absent_ignored():
    app = RobotApplication()
    assert app.handle_event(make_event("PERSON_LEFT", 0.0)) == []
    assert app.handle_event(make_event("TICK", 100.0)) == []
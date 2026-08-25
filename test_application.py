"""Tests for the robot greeting application."""

import pytest

from robot_application import Event, Effect, RobotApplication


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _event(event_type: str, timestamp: float, person_id: str | None = None) -> Event:
    return Event(event_type=event_type, timestamp=timestamp, person_id=person_id)


def _effect_values(effects: list[Effect]) -> list[tuple[str, str]]:
    return [(e.effect_type, e.value) for e in effects]


# ---------------------------------------------------------------------------
# 1. First greeting & repeated entry
# ---------------------------------------------------------------------------
class TestFirstGreeting:
    def test_first_person_entered_produces_wave_and_welcome(self):
        app = RobotApplication()
        effects = app.handle_event(_event("PERSON_ENTERED", 0.0))
        assert _effect_values(effects) == [
            ("ROBOT_ACTION", "wave_hand"),
            ("SPEECH", "欢迎光临"),
        ]

    def test_repeated_entry_within_same_session_produces_nothing(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        effects = app.handle_event(_event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_each_effect_has_a_reason(self):
        app = RobotApplication()
        effects = app.handle_event(_event("PERSON_ENTERED", 0.0))
        assert all(e.reason for e in effects)


# ---------------------------------------------------------------------------
# 2. Conversation & meeting suppression
# ---------------------------------------------------------------------------
class TestBusySuppression:
    def test_person_entered_during_conversation_is_suppressed(self):
        app = RobotApplication()
        app.handle_event(_event("CONVERSATION_STARTED", 0.0))
        effects = app.handle_event(_event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_no_greeting_after_conversation_ends(self):
        app = RobotApplication()
        app.handle_event(_event("CONVERSATION_STARTED", 0.0))
        app.handle_event(_event("PERSON_ENTERED", 1.0))
        app.handle_event(_event("CONVERSATION_ENDED", 2.0))
        # No补发 – the person was already "handled" during the conversation.
        assert app.snapshot().greeted is True

    def test_person_entered_during_meeting_is_suppressed(self):
        app = RobotApplication()
        app.handle_event(_event("MEETING_STARTED", 0.0))
        effects = app.handle_event(_event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_farewell_suppressed_during_conversation(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("CONVERSATION_STARTED", 1.0))
        app.handle_event(_event("PERSON_LEFT", 2.0))
        # TICK at t=12 (10s after left) but conversation still active.
        effects = app.handle_event(_event("TICK", 12.0))
        assert effects == []

    def test_farewell_emitted_after_conversation_ends_via_tick(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("CONVERSATION_STARTED", 1.0))
        app.handle_event(_event("PERSON_LEFT", 2.0))
        app.handle_event(_event("TICK", 12.0))  # still busy, suppressed
        app.handle_event(_event("CONVERSATION_ENDED", 13.0))
        effects = app.handle_event(_event("TICK", 14.0))
        assert _effect_values(effects) == [("SPEECH", "送客")]


# ---------------------------------------------------------------------------
# 3. Absence timeout & single farewell
# ---------------------------------------------------------------------------
class TestAbsenceTimeout:
    def test_no_farewell_before_timeout(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 5.0))
        effects = app.handle_event(_event("TICK", 14.0))  # 9s after left
        assert effects == []

    def test_farewell_at_exactly_timeout(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 5.0))
        effects = app.handle_event(_event("TICK", 15.0))  # 10s after left
        assert _effect_values(effects) == [("SPEECH", "送客")]

    def test_farewell_only_once(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 5.0))
        app.handle_event(_event("TICK", 15.0))  # farewell
        effects = app.handle_event(_event("TICK", 16.0))
        assert effects == []

    def test_custom_timeout(self):
        app = RobotApplication(absence_timeout_s=5.0)
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 10.0))
        effects = app.handle_event(_event("TICK", 14.0))  # 4s, not yet
        assert effects == []
        effects = app.handle_event(_event("TICK", 15.0))  # 5s, farewell
        assert _effect_values(effects) == [("SPEECH", "送客")]


# ---------------------------------------------------------------------------
# 4. Brief absence then return
# ---------------------------------------------------------------------------
class TestBriefAbsenceReturn:
    def test_return_within_timeout_no_farewell_no_greeting(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 5.0))
        # Return after 3 seconds (< 10s timeout)
        effects = app.handle_event(_event("PERSON_ENTERED", 8.0))
        assert effects == []
        # A later TICK should not farewell because the person is back.
        effects = app.handle_event(_event("TICK", 20.0))
        assert effects == []

    def test_return_after_timeout_starts_new_session(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        app.handle_event(_event("PERSON_LEFT", 5.0))
        app.handle_event(_event("TICK", 15.0))  # farewell confirmed
        effects = app.handle_event(_event("PERSON_ENTERED", 20.0))
        assert _effect_values(effects) == [
            ("ROBOT_ACTION", "wave_hand"),
            ("SPEECH", "欢迎光临"),
        ]


# ---------------------------------------------------------------------------
# 5. Full scenario from the spec table
# ---------------------------------------------------------------------------
class TestSpecScenario:
    def test_full_spec_table(self):
        app = RobotApplication()

        # t=0  PERSON_ENTERED  -> wave + welcome
        assert _effect_values(app.handle_event(_event("PERSON_ENTERED", 0))) == [
            ("ROBOT_ACTION", "wave_hand"),
            ("SPEECH", "欢迎光临"),
        ]
        # t=1  PERSON_ENTERED  -> none
        assert app.handle_event(_event("PERSON_ENTERED", 1)) == []
        # t=2  CONVERSATION_STARTED -> none
        assert app.handle_event(_event("CONVERSATION_STARTED", 2)) == []
        # t=3  PERSON_ENTERED  -> none (busy)
        assert app.handle_event(_event("PERSON_ENTERED", 3)) == []
        # t=4  CONVERSATION_ENDED -> none
        assert app.handle_event(_event("CONVERSATION_ENDED", 4)) == []
        # t=5  PERSON_LEFT -> none
        assert app.handle_event(_event("PERSON_LEFT", 5)) == []
        # t=14 TICK -> none (9s)
        assert app.handle_event(_event("TICK", 14)) == []
        # t=15 TICK -> farewell
        assert _effect_values(app.handle_event(_event("TICK", 15))) == [
            ("SPEECH", "送客"),
        ]
        # t=16 TICK -> none
        assert app.handle_event(_event("TICK", 16)) == []
        # t=20 PERSON_ENTERED -> wave + welcome (new session)
        assert _effect_values(app.handle_event(_event("PERSON_ENTERED", 20))) == [
            ("ROBOT_ACTION", "wave_hand"),
            ("SPEECH", "欢迎光临"),
        ]


# ---------------------------------------------------------------------------
# 6. snapshot() isolation
# ---------------------------------------------------------------------------
class TestSnapshotIsolation:
    def test_snapshot_returns_current_state(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        snap = app.snapshot()
        assert snap.person_present is True
        assert snap.greeted is True

    def test_mutating_snapshot_does_not_affect_internal_state(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        snap = app.snapshot()
        snap.person_present = False
        snap.greeted = False
        snap.left_at = 999.0
        # Internal state unchanged
        assert app.snapshot().person_present is True
        assert app.snapshot().greeted is True
        assert app.snapshot().left_at is None

    def test_snapshot_independent_calls(self):
        app = RobotApplication()
        snap1 = app.snapshot()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        snap2 = app.snapshot()
        assert snap1.person_present is False
        assert snap2.person_present is True


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------
class TestEdgeCases:
    def test_unknown_event_type_returns_empty(self):
        app = RobotApplication()
        assert app.handle_event(_event("UNKNOWN", 0.0)) == []

    def test_person_left_when_nobody_present(self):
        app = RobotApplication()
        assert app.handle_event(_event("PERSON_LEFT", 0.0)) == []

    def test_tick_when_person_present(self):
        app = RobotApplication()
        app.handle_event(_event("PERSON_ENTERED", 0.0))
        assert app.handle_event(_event("TICK", 100.0)) == []

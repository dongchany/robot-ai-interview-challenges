import unittest

from robot_application import Effect, Event, RobotApplication


def values(effects):
    return [(effect.effect_type, effect.value) for effect in effects]


class RobotApplicationTest(unittest.TestCase):
    def test_first_greeting_and_duplicate_enter(self):
        app = RobotApplication()

        self.assertEqual(
            values(app.handle_event(Event("PERSON_ENTERED", 0, "p1"))),
            [
                ("ROBOT_ACTION", "wave_hand"),
                ("SPEECH", "欢迎光临"),
            ],
        )
        self.assertEqual(app.handle_event(Event("PERSON_ENTERED", 1, "p1")), [])


    def test_conversation_and_meeting_suppress_effects_without_backfill(self):
        app = RobotApplication()

        self.assertEqual(app.handle_event(Event("CONVERSATION_STARTED", 0)), [])
        self.assertEqual(app.handle_event(Event("PERSON_ENTERED", 1, "p1")), [])
        self.assertEqual(app.handle_event(Event("CONVERSATION_ENDED", 2)), [])
        self.assertEqual(app.handle_event(Event("PERSON_ENTERED", 3, "p1")), [])

        self.assertEqual(app.handle_event(Event("PERSON_LEFT", 4, "p1")), [])
        self.assertEqual(app.handle_event(Event("MEETING_STARTED", 5)), [])
        self.assertEqual(app.handle_event(Event("TICK", 14)), [])
        self.assertEqual(app.handle_event(Event("MEETING_ENDED", 15)), [])
        self.assertEqual(app.handle_event(Event("TICK", 16)), [])


    def test_farewell_after_ten_seconds_and_only_once(self):
        app = RobotApplication()

        app.handle_event(Event("PERSON_ENTERED", 0, "p1"))
        self.assertEqual(app.handle_event(Event("PERSON_LEFT", 5, "p1")), [])
        self.assertEqual(app.handle_event(Event("TICK", 14, "p1")), [])
        self.assertEqual(
            values(app.handle_event(Event("TICK", 15, "p1"))),
            [("SPEECH", "欢迎下次光临")],
        )
        self.assertEqual(app.handle_event(Event("TICK", 16, "p1")), [])


    def test_short_absence_return_cancels_farewell_and_does_not_repeat_greeting(self):
        app = RobotApplication()

        app.handle_event(Event("PERSON_ENTERED", 0, "p1"))
        app.handle_event(Event("PERSON_LEFT", 5, "p1"))

        self.assertEqual(app.handle_event(Event("PERSON_ENTERED", 9, "p1")), [])
        self.assertEqual(app.handle_event(Event("TICK", 15, "p1")), [])


    def test_enter_again_after_confirmed_absence_starts_new_reception(self):
        app = RobotApplication()

        self.assertEqual(
            values(app.handle_event(Event("PERSON_ENTERED", 0, "p1"))),
            [
                ("ROBOT_ACTION", "wave_hand"),
                ("SPEECH", "欢迎光临"),
            ],
        )
        app.handle_event(Event("PERSON_LEFT", 5, "p1"))
        app.handle_event(Event("TICK", 15, "p1"))

        self.assertEqual(
            values(app.handle_event(Event("PERSON_ENTERED", 20, "p1"))),
            [
                ("ROBOT_ACTION", "wave_hand"),
                ("SPEECH", "欢迎光临"),
            ],
        )


    def test_required_timeline_from_document(self):
        app = RobotApplication()

        scenario = [
            (Event("PERSON_ENTERED", 0, "p1"), [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]),
            (Event("PERSON_ENTERED", 1, "p1"), []),
            (Event("CONVERSATION_STARTED", 2), []),
            (Event("PERSON_ENTERED", 3, "p1"), []),
            (Event("CONVERSATION_ENDED", 4), []),
            (Event("PERSON_LEFT", 5, "p1"), []),
            (Event("TICK", 14), []),
            (Event("TICK", 15), [("SPEECH", "欢迎下次光临")]),
            (Event("TICK", 16), []),
            (Event("PERSON_ENTERED", 20, "p1"), [("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")]),
        ]

        for event, expected in scenario:
            self.assertEqual(values(app.handle_event(event)), expected)


    def test_snapshot_is_isolated_from_internal_state(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0, "p1"))

        snapshot = app.snapshot()
        snapshot["people"]["p1"]["present"] = False
        snapshot["interaction"]["conversation_active"] = True

        next_snapshot = app.snapshot()
        self.assertIs(next_snapshot["people"]["p1"]["present"], True)
        self.assertIs(next_snapshot["interaction"]["conversation_active"], False)


    def test_unknown_event_type_is_rejected(self):
        app = RobotApplication()

        with self.assertRaises(ValueError):
            app.handle_event(Event("UNKNOWN", 0))


if __name__ == "__main__":
    unittest.main()

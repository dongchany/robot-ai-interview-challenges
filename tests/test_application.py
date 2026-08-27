import unittest

from robot_application import Event, RobotApplication


def event(kind, timestamp):
    return Event(kind, timestamp)


def values(effects):
    return [(effect.effect_type, effect.value) for effect in effects]


class RobotApplicationTests(unittest.TestCase):
    def test_first_greeting_and_duplicate_entry(self):
        app = RobotApplication()
        self.assertEqual(values(app.handle_event(event("PERSON_ENTERED", 0))), [
            ("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")
        ])
        self.assertEqual(app.handle_event(event("PERSON_ENTERED", 1)), [])

    def test_conversation_and_meeting_suppress_actions_without_replay(self):
        app = RobotApplication()
        app.handle_event(event("CONVERSATION_STARTED", 0))
        self.assertEqual(app.handle_event(event("PERSON_ENTERED", 1)), [])
        self.assertEqual(app.handle_event(event("CONVERSATION_ENDED", 2)), [])
        app.handle_event(event("MEETING_STARTED", 3))
        self.assertEqual(app.handle_event(event("PERSON_LEFT", 4)), [])
        self.assertEqual(app.handle_event(event("TICK", 14)), [])
        self.assertEqual(app.handle_event(event("MEETING_ENDED", 15)), [])
        self.assertEqual(app.handle_event(event("TICK", 20)), [])

    def test_goodbye_at_ten_seconds_and_only_once(self):
        app = RobotApplication()
        app.handle_event(event("PERSON_ENTERED", 0))
        app.handle_event(event("PERSON_LEFT", 5))
        self.assertEqual(app.handle_event(event("TICK", 14)), [])
        self.assertEqual(values(app.handle_event(event("TICK", 15))), [
            ("ROBOT_ACTION", "see_off"), ("SPEECH", "谢谢光临")
        ])
        self.assertEqual(app.handle_event(event("TICK", 16)), [])

    def test_short_absence_return_does_not_greet_or_say_goodbye(self):
        app = RobotApplication()
        app.handle_event(event("PERSON_ENTERED", 0))
        app.handle_event(event("PERSON_LEFT", 5))
        self.assertEqual(app.handle_event(event("PERSON_ENTERED", 9)), [])
        self.assertEqual(app.handle_event(event("TICK", 20)), [])

    def test_confirmed_departure_allows_new_greeting(self):
        app = RobotApplication()
        app.handle_event(event("PERSON_ENTERED", 0))
        app.handle_event(event("PERSON_LEFT", 5))
        app.handle_event(event("TICK", 15))
        self.assertEqual(values(app.handle_event(event("PERSON_ENTERED", 20))), [
            ("ROBOT_ACTION", "wave_hand"), ("SPEECH", "欢迎光临")
        ])

    def test_snapshot_is_detached_from_internal_state(self):
        app = RobotApplication()
        app.handle_event(event("PERSON_ENTERED", 0))
        snapshot = app.snapshot()
        snapshot["present"] = False
        snapshot["nested"] = {"changed": True}
        self.assertTrue(app.snapshot()["present"])
        self.assertNotIn("nested", app.snapshot())


if __name__ == "__main__":
    unittest.main()


    def test_conversation_suppresses_farewell(self):
              app = RobotApplication()
              app.handle_event(make_event("PERSON_ENTERED", 0))
              app.handle_event(make_event("CONVERSATION_STARTED", 1))
              app.handle_event(make_event("PERSON_LEFT", 2))
              effects = app.handle_event(make_event("TICK", 15))
              assert effects == []

    def test_meeting_suppresses_farewell(self):
              app = RobotApplication()
              app.handle_event(make_event("PERSON_ENTERED", 0))
              app.handle_event(make_event("MEETING_STARTED", 1))
              app.handle_event(make_event("PERSON_LEFT", 2))
              effects = app.handle_event(make_event("TICK", 15))
              assert effects == []


class TestBriefReturn:
      def test_brief_return_no_new_greet(self):
                app = RobotApplication()
                app.handle_event(make_event("PERSON_ENTERED", 0))
                app.handle_event(make_event("PERSON_LEFT", 5))
                effects = app.handle_event(make_event("PERSON_ENTERED", 9))
                assert effects == []
                snap = app.snapshot()
                assert snap.person_present is True
                assert snap.left_at is None

      def test_full_absence_then_new_greet(self):
                app = RobotApplication()
                app.handle_event(make_event("PERSON_ENTERED", 0))
                app.handle_event(make_event("PERSON_LEFT", 5))
                app.handle_event(make_event("TICK", 15))
                effects = app.handle_event(make_event("PERSON_ENTERED", 20))
                assert len(effects) == 2
                assert effects[0].action == "wave_hand"
                assert effects[1].action == "欢迎光临"


class TestSnapshot:
      def test_snapshot_is_deepcopy(self):
                app = RobotApplication()
                app.handle_event(make_event("PERSON_ENTERED", 0))
                snap1 = app.snapshot()
                snap1.person_present = False
                snap2 = app.snapshot()
                assert snap2.person_present is True


class TestUnknownEvent:
      def test_unknown_event_no_effect(self):
                app = RobotApplication()
                effects = app.handle_event(make_event("UNKNOWN", 0))
                assert effects == []
        

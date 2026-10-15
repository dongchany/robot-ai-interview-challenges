from robot_application.application import RobotApplication
from robot_application.models import Event



def test_first_welcome():

    app = RobotApplication()


    effects = app.handle_event(
        Event(
            "PERSON_ENTERED",
            0
        )
    )


    assert len(effects) == 2

    assert effects[0].value == "wave_hand"

    assert effects[1].value == "欢迎光临"




def test_repeat_enter_no_welcome():

    app = RobotApplication()


    app.handle_event(
        Event("PERSON_ENTERED",0)
    )


    effects = app.handle_event(
        Event("PERSON_ENTERED",1)
    )


    assert effects == []





def test_conversation_blocks_actions():

    app = RobotApplication()


    app.handle_event(
        Event(
            "CONVERSATION_STARTED",
            1
        )
    )


    effects = app.handle_event(
        Event(
            "PERSON_ENTERED",
            2
        )
    )


    assert effects == []





def test_goodbye_after_10_seconds():

    app = RobotApplication()


    app.handle_event(
        Event(
            "PERSON_LEFT",
            0
        )
    )


    assert app.handle_event(
        Event(
            "TICK",
            9
        )
    ) == []


    effects = app.handle_event(
        Event(
            "TICK",
            10
        )
    )


    assert effects[0].value == "goodbye"





def test_goodbye_only_once():

    app = RobotApplication()


    app.handle_event(
        Event(
            "PERSON_LEFT",
            0
        )
    )


    app.handle_event(
        Event(
            "TICK",
            10
        )
    )


    effects = app.handle_event(
        Event(
            "TICK",
            20
        )
    )


    assert effects == []





def test_return_before_timeout_no_goodbye():

    app = RobotApplication()


    app.handle_event(
        Event(
            "PERSON_ENTERED",
            0
        )
    )


    app.handle_event(
        Event(
            "PERSON_LEFT",
            5
        )
    )


    app.handle_event(
        Event(
            "PERSON_ENTERED",
            8
        )
    )


    effects = app.handle_event(
        Event(
            "TICK",
            20
        )
    )


    assert effects == []





def test_enter_after_completed_leave_is_new_process():

    app = RobotApplication()


    app.handle_event(
        Event(
            "PERSON_ENTERED",
            0
        )
    )


    app.handle_event(
        Event(
            "PERSON_LEFT",
            5
        )
    )


    app.handle_event(
        Event(
            "TICK",
            15
        )
    )


    effects = app.handle_event(
        Event(
            "PERSON_ENTERED",
            20
        )
    )


    assert effects[0].value == "wave_hand"





def test_snapshot_isolated():

    app = RobotApplication()


    app.handle_event(
        Event(
            "PERSON_ENTERED",
            0
        )
    )


    snapshot = app.snapshot()


    snapshot.welcomed = False


    real_state = app.snapshot()


    assert real_state.welcomed is True
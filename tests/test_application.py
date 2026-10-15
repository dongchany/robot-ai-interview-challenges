from robot_application.application import RobotApplication
from robot_application.models import Event, State


def send(robot, event_type, timestamp, person_id=None):
    """
    简化发送事件
    """
    return robot.handle_event(
        Event(
            event_type=event_type,
            timestamp=timestamp,
            person_id=person_id
        )
    )


def test_first_enter_welcome_and_repeat_enter_suppressed():
    """
    首次进入触发欢迎，重复进入不重复欢迎
    """

    robot = RobotApplication()

    effects = send(
        robot,
        "PERSON_ENTERED",
        0,
        "001"
    )

    assert robot.snapshot()["state"] == State.GREETING

    assert [
        (effect.effect_type, effect.value)
        for effect in effects
    ] == [
        ("ROBOT_ACTION", "wave_hand"),
        ("WELCOME", "欢迎光临")
    ]

    # 已经处于迎宾状态，再次进入不重复欢迎
    effects = send(
        robot,
        "PERSON_ENTERED",
        1,
        "001"
    )

    assert effects == []


def test_conversation_suppresses_new_person():
    """
    对话期间不响应新的进入事件
    """

    robot = RobotApplication()

    send(
        robot,
        "PERSON_ENTERED",
        0,
        "001"
    )

    send(
        robot,
        "CONVERSATION_STARTED",
        1
    )

    effects = send(
        robot,
        "PERSON_ENTERED",
        2,
        "002"
    )

    assert robot.snapshot()["state"] == State.CONVERSATION

    assert effects == []


def test_conversation_started_before_entry_suppresses_welcome():
    """
    对话已开始时有人进入，不输出迎宾效果
    """

    robot = RobotApplication()

    send(robot, "CONVERSATION_STARTED", 0)
    effects = send(robot, "PERSON_ENTERED", 1, "001")

    assert effects == []
    assert robot.snapshot()["state"] == State.CONVERSATION


def test_goodbye_after_timeout_only_once():
    """
    离开超过10秒后送客，并且只送客一次
    """

    robot = RobotApplication()

    send(robot, "PERSON_ENTERED", 0, "001")

    send(robot, "CONVERSATION_STARTED", 1)

    send(robot, "CONVERSATION_ENDED", 1.5)

    send(robot, "PERSON_LEFT", 2)

    # 离开9秒，不送客
    effects = send(
        robot,
        "TICK",
        11
    )

    assert effects == []

    # 离开10秒，送客
    effects = send(
        robot,
        "TICK",
        12
    )

    assert len(effects) == 1

    assert effects[0].effect_type == "GOODBYE"

    assert robot.snapshot()["state"] == State.IDLE

    # 再次tick，不重复送客
    effects = send(
        robot,
        "TICK",
        20
    )

    assert effects == []


def test_return_before_timeout_does_not_welcome_again():
    """
    短暂离开后回来，不重新迎宾，恢复交流
    """

    robot = RobotApplication()

    send(robot, "PERSON_ENTERED", 0, "001")

    send(robot, "CONVERSATION_STARTED", 1)

    send(robot, "CONVERSATION_ENDED", 1.5)

    send(robot, "PERSON_LEFT", 2)

    effects = send(
        robot,
        "PERSON_ENTERED",
        5,
        "001"
    )

    assert effects == []

    assert robot.snapshot()["state"] == State.GREETING


def test_after_complete_leave_enter_again_welcome():
    """
    完整离场后再次进入，重新欢迎
    """

    robot = RobotApplication()

    send(robot, "PERSON_ENTERED", 0, "001")

    send(robot, "CONVERSATION_STARTED", 1)

    send(robot, "CONVERSATION_ENDED", 1.5)

    send(robot, "PERSON_LEFT", 2)

    # 超过10秒
    send(
        robot,
        "TICK",
        20
    )

    effects = send(
        robot,
        "PERSON_ENTERED",
        30,
        "002"
    )

    assert len(effects) == 2

    assert effects[0].value == "wave_hand"

    assert effects[1].value == "欢迎光临"

    assert robot.snapshot()["state"] == State.GREETING


def test_snapshot_isolation():
    """
    snapshot返回值修改不会影响内部状态
    """

    robot = RobotApplication()

    send(
        robot,
        "PERSON_ENTERED",
        0,
        "001"
    )

    snapshot = robot.snapshot()

    # 修改外部拿到的数据
    snapshot["person_id"] = "hacker"

    new_snapshot = robot.snapshot()

    assert new_snapshot["person_id"] == "001"


def test_conversation_suppresses_goodbye_without_backfill():
    """
    对话期间离开不送客，对话结束后也不补发
    """

    robot = RobotApplication()

    send(robot, "PERSON_ENTERED", 0, "001")
    send(robot, "CONVERSATION_STARTED", 1)

    assert send(robot, "PERSON_LEFT", 2, "001") == []
    assert send(robot, "TICK", 12) == []
    assert send(robot, "CONVERSATION_ENDED", 13) == []
    assert send(robot, "TICK", 20) == []
    assert robot.snapshot()["state"] == State.IDLE


def test_return_before_tick_confirmation_cancels_goodbye():
    """
    离场尚未由TICK确认时返回，不应对已返回人员送客
    """

    robot = RobotApplication()

    send(robot, "PERSON_ENTERED", 0, "001")
    send(robot, "PERSON_LEFT", 2, "001")

    assert send(robot, "PERSON_ENTERED", 12, "001") == []
    assert send(robot, "TICK", 12) == []
    assert robot.snapshot()["state"] == State.GREETING


def test_required_event_sequence():
    """
    覆盖题目给出的完整事件序列
    """

    robot = RobotApplication()

    assert len(send(robot, "PERSON_ENTERED", 0, "001")) == 2
    assert send(robot, "PERSON_ENTERED", 1, "001") == []
    assert send(robot, "CONVERSATION_STARTED", 2) == []
    assert send(robot, "PERSON_ENTERED", 3, "002") == []
    assert send(robot, "CONVERSATION_ENDED", 4) == []
    assert send(robot, "PERSON_LEFT", 5, "001") == []
    assert send(robot, "TICK", 14) == []
    assert len(send(robot, "TICK", 15)) == 1
    assert send(robot, "TICK", 16) == []
    assert len(send(robot, "PERSON_ENTERED", 20, "001")) == 2

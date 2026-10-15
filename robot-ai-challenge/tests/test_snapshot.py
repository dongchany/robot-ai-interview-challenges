"""snapshot() 隔离性测试。"""

import pytest

from robot_application.application import RobotApplication
from robot_application.models import Event


def test_snapshot_is_deep_isolated():
    app = RobotApplication()
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))

    snap = app.snapshot()
    assert snap["sessions"]["p1"].present is True

    # 外部修改快照内容
    snap["sessions"]["p1"].present = False
    snap["sessions"]["p1"].welcomed = True
    snap["activities"]["conversation"] = True
    snap["absence_timeout_s"] = 999

    # 不影响内部状态
    assert app.snapshot()["sessions"]["p1"].present is True
    assert app.snapshot()["sessions"]["p1"].welcomed is True  # 迎宾本来已置位
    assert app.snapshot()["activities"]["conversation"] is False
    assert app.snapshot()["absence_timeout_s"] == 10.0

    # 修改内部状态后旧快照不受影响（快照是当时的副本）
    snap2 = app.snapshot()
    app.handle_event(Event("PERSON_LEFT", 1.0, "p1"))
    assert snap2["sessions"]["p1"].present is True


def test_snapshot_supports_two_apps_independently():
    """无全局可变状态：两个实例互不影响。"""
    app_a = RobotApplication()
    app_b = RobotApplication()

    app_a.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app_b.handle_event(Event("MEETING_STARTED", 0.0))

    assert app_b.snapshot()["sessions"] == {}
    assert app_a.snapshot()["activities"]["meeting"] is False

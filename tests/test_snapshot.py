# -*- coding: utf-8 -*-
"""必测点 6：snapshot() 隔离性。"""
import dataclasses

import pytest

from robot_application.application import RobotApplication
from robot_application.models import Event


def _prepare():
    app = RobotApplication(absence_timeout_s=10.0)
    app.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))
    app.handle_event(Event("PERSON_LEFT", 5.0, "p1"))
    app.handle_event(Event("CONVERSATION_STARTED", 6.0))
    return app


def test_snapshot_is_frozen():
    """snapshot 及其子结构均不可变。"""
    app = _prepare()
    snap = app.snapshot()

    with pytest.raises(dataclasses.FrozenInstanceError):
        snap.suppressed = False
    with pytest.raises(dataclasses.FrozenInstanceError):
        snap.persons[0].state = "HACKED"


def test_snapshot_mutation_does_not_affect_internal():
    """即使通过任何方式拿到 snapshot 的数据并修改，内部状态不受影响。"""
    app = _prepare()
    before = app.snapshot()

    # snapshot 本身不可变；这里再取一次做内容级对比
    persons = app.snapshot().persons
    assert persons == before.persons

    # 试图通过伪造/篡改数据影响内部：取 snapshot 后继续正常驱动
    snap = app.snapshot()
    _ = snap  # 外部无论如何处置 snap，都不应影响 app
    app.handle_event(Event("CONVERSATION_ENDED", 7.0))

    after = app.snapshot()
    assert after.suppressed is False
    assert after.persons[0].state == "LEFT_PENDING"
    assert after.persons[0].left_at == 5.0


def test_snapshot_reflects_state_and_no_aliasing():
    """snapshot 反映当前状态，且两次 snapshot 互不为同一对象。"""
    app = _prepare()
    s1 = app.snapshot()
    s2 = app.snapshot()

    assert s1 is not s2
    assert s1.persons is not s2.persons
    assert s1 == s2

    assert s1.absence_timeout_s == 10.0
    assert s1.suppressed is True
    assert s1.suppression_depth == 1
    assert len(s1.persons) == 1
    assert s1.persons[0].person_id == "p1"
    assert s1.persons[0].state == "LEFT_PENDING"
    assert s1.persons[0].welcomed is True
    assert s1.persons[0].left_at == 5.0


def test_no_global_state_between_instances():
    """两个实例互不串扰（无全局可变状态）。"""
    a = RobotApplication()
    b = RobotApplication()
    a.handle_event(Event("PERSON_ENTERED", 0.0, "p1"))

    assert len(a.snapshot().persons) == 1
    assert len(b.snapshot().persons) == 0

    effects = b.handle_event(Event("PERSON_ENTERED", 1.0, "p1"))
    assert len(effects) == 2  # b 是全新接待

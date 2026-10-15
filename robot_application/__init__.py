# -*- coding: utf-8 -*-
"""简化机器人迎宾应用。

公共接口：
    from robot_application.models import Event, Effect
    from robot_application.application import RobotApplication
"""
from .models import Effect, Event  # noqa: F401
from .application import RobotApplication  # noqa: F401

__all__ = ["Event", "Effect", "RobotApplication"]

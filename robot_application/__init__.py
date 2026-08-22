# robot_application/__init__.py
"""机器人迎宾应用核心业务包。"""
from .models import Event, Effect
from .application import RobotApplication

__all__ = ["Event", "Effect", "RobotApplication"]

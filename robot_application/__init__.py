"""机器人迎宾应用 —— 简化实现。

对外暴露公共接口：
- Event / Effect：数据模型（不可变）。
- RobotApplication：入口，处理事件并返回本次新产生的效果。
"""

from .application import RobotApplication
from .models import Effect, Event

__all__ = ["Event", "Effect", "RobotApplication"]

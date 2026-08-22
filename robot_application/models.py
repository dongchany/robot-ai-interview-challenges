# robot_application/models.py
"""数据契约：事件与效果。

业务模块与外部世界（ROS 2、相机、语音等）只通过这两个不可变数据类交互，
因此业务逻辑本身不依赖任何硬件 / 中间件 SDK。
"""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Event:
    """一条输入事件。frozen 保证事件不可被误改。"""

    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    """一个待执行的输出效果。frozen 保证效果不可被误改。"""

    effect_type: str
    value: str
    reason: str

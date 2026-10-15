"""公共数据模型：事件（输入）与效果（输出）。

Event 与 Effect 均为不可变值对象，保证在应用内部传递时不会被意外修改。
"""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Event:
    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    effect_type: str
    value: str
    reason: str

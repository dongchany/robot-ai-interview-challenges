"""数据模型：事件与效果。

这两个类型是公共契约，导入路径与字段不可改动。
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

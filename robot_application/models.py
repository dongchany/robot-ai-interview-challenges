"""公共数据模型。

严格保留原题公共接口，不增加任何业务逻辑或额外字段。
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

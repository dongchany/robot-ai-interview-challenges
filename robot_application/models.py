from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Event:
    """
    外部输入事件

    event_type:
        事件类型，例如：
        PERSON_ENTERED
        PERSON_LEFT
        TICK

    timestamp:
        事件发生时间，单位秒

    person_id:
        人员ID，可选
    """

    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    """
    机器人产生的效果

    effect_type:
        效果类型，例如：
        ROBOT_ACTION
        SPEECH

    value:
        具体动作，例如：
        wave_hand
        goodbye

    reason:
        产生原因
    """

    effect_type: str
    value: str
    reason: str
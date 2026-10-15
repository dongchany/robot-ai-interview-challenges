# -*- coding: utf-8 -*-
"""公共数据模型与常量。

本模块是稳定契约：Event / Effect 的定义按题目要求固定，
内部模块只依赖这里，不依赖 ROS 2、相机或任何硬件 SDK。
"""
from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# 输入事件类型（字符串常量，与 Event.event_type 对应）
# ---------------------------------------------------------------------------
PERSON_ENTERED = "PERSON_ENTERED"
PERSON_LEFT = "PERSON_LEFT"
CONVERSATION_STARTED = "CONVERSATION_STARTED"
CONVERSATION_ENDED = "CONVERSATION_ENDED"
MEETING_STARTED = "MEETING_STARTED"
MEETING_ENDED = "MEETING_ENDED"
TICK = "TICK"

KNOWN_EVENT_TYPES = frozenset(
    {
        PERSON_ENTERED,
        PERSON_LEFT,
        CONVERSATION_STARTED,
        CONVERSATION_ENDED,
        MEETING_STARTED,
        MEETING_ENDED,
        TICK,
    }
)

# 抑制窗口类事件：窗口内不输出迎宾 / 送客 / 机器人动作
SUPPRESSION_OPEN_EVENTS = frozenset({CONVERSATION_STARTED, MEETING_STARTED})
SUPPRESSION_CLOSE_EVENTS = frozenset({CONVERSATION_ENDED, MEETING_ENDED})


# ---------------------------------------------------------------------------
# 输出效果类型
# ---------------------------------------------------------------------------
class EffectType:
    ROBOT_ACTION = "ROBOT_ACTION"  # 机器人动作，如 wave_hand
    SPEECH = "SPEECH"              # 语音播报，如 "欢迎光临"


@dataclass(frozen=True)
class Event:
    """输入事件。timestamp 单位为秒，假定单调不减。"""

    event_type: str
    timestamp: float
    person_id: Optional[str] = None


@dataclass(frozen=True)
class Effect:
    """输出效果。reason 为人类可读的解释，便于日志与排查。"""

    effect_type: str
    value: str
    reason: str

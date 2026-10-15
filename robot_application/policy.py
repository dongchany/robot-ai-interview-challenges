# -*- coding: utf-8 -*-
"""迎宾 / 送客策略（GreetingPolicy）。

谁拥有什么：
- 本模块不拥有任何状态，是纯函数集合：把"迎宾 / 送客"的意图
  翻译成具体的 Effect 序列。
- 换迎宾话术、加 VIP 个性化问候，只改这里，不碰状态机。
"""
from typing import List, Optional

from .models import Effect, EffectType

GREET_SPEECH = "欢迎光临"
FAREWELL_SPEECH = "欢迎下次光临"
WAVE_HAND = "wave_hand"


def greet_effects(person_id: Optional[str], timestamp: float) -> List[Effect]:
    """迎宾：挥手 + 欢迎光临。"""
    who = f"person={person_id}" if person_id is not None else "person=匿名"
    return [
        Effect(
            effect_type=EffectType.ROBOT_ACTION,
            value=WAVE_HAND,
            reason=f"迎宾：{who} 于 t={timestamp} 进入且当前空闲",
        ),
        Effect(
            effect_type=EffectType.SPEECH,
            value=GREET_SPEECH,
            reason=f"迎宾：{who} 于 t={timestamp} 进入且当前空闲",
        ),
    ]


def farewell_effects(person_id: Optional[str], timestamp: float) -> List[Effect]:
    """送客：挥手 + 欢迎下次光临。"""
    who = f"person={person_id}" if person_id is not None else "person=匿名"
    return [
        Effect(
            effect_type=EffectType.ROBOT_ACTION,
            value=WAVE_HAND,
            reason=f"送客：{who} 离开满超时时间，于 t={timestamp} 由 TICK 确认",
        ),
        Effect(
            effect_type=EffectType.SPEECH,
            value=FAREWELL_SPEECH,
            reason=f"送客：{who} 离开满超时时间，于 t={timestamp} 由 TICK 确认",
        ),
    ]

"""纯业务规则：(state, event, timeout) -> (new_state, effects)。

本模块是唯一承载迎宾业务逻辑的地方。它是无副作用的纯函数层：
读入当前状态，计算并返回新状态，以及「本次事件新产生」的效果。

它不直接依赖 ROS 2、相机或硬件 SDK，只产出 ``Effect`` 值，
由下游（如 robot_bridge）决定如何执行。
"""

from dataclasses import replace
from typing import List, Tuple

from .models import Effect, Event
from .state import ReceptionState

# 效果模板（不可变，直接复用）
WELCOME_EFFECTS: Tuple[Effect, ...] = (
    Effect(effect_type="ROBOT_ACTION", value="wave_hand", reason="迎宾动作"),
    Effect(effect_type="SPEECH", value="欢迎光临", reason="迎宾语"),
)

FAREWELL_EFFECTS: Tuple[Effect, ...] = (
    Effect(effect_type="SPEECH", value="谢谢光临", reason="送宾语"),
)


def apply(
    state: ReceptionState,
    event: Event,
    absence_timeout_s: float,
) -> Tuple[ReceptionState, List[Effect]]:
    """处理单个事件，返回 (新状态, 本次新产生的效果列表)。"""
    effects: List[Effect] = []
    kind = event.event_type

    if kind == "PERSON_ENTERED":
        state = _on_person_entered(state, effects)
    elif kind == "PERSON_LEFT":
        state = _on_person_left(state, event)
    elif kind == "CONVERSATION_STARTED":
        state = replace(state, conversation=True)
    elif kind == "CONVERSATION_ENDED":
        state = replace(state, conversation=False)
    elif kind == "MEETING_STARTED":
        state = replace(state, meeting=True)
    elif kind == "MEETING_ENDED":
        state = replace(state, meeting=False)
    elif kind == "TICK":
        state = _on_tick(state, event, absence_timeout_s, effects)

    return state, effects


def _on_person_entered(state: ReceptionState, effects: List[Effect]) -> ReceptionState:
    if state.person_present:
        # 规则 2：同一次持续在场期间，不重复迎宾。
        return state

    if state.pending_farewell:
        # 规则 5：离场未确认（送客未触发）又返回 —— 取消送客，也不重复迎宾。
        return replace(
            state,
            person_present=True,
            pending_farewell=False,
            left_at=None,
        )

    # 全新接待（首次到达，或已完成离场确认后的再次进入）。
    # 规则 3：对话/会议期间不输出迎宾，结束后也不补发。
    if state.busy:
        return replace(state, person_present=True)

    effects.extend(WELCOME_EFFECTS)
    return replace(state, person_present=True)


def _on_person_left(state: ReceptionState, event: Event) -> ReceptionState:
    if not state.person_present:
        return state
    # 规则 4：送客由 TICK 在离场满 10 秒后触发，离开时不做任何输出。
    return replace(
        state,
        person_present=False,
        pending_farewell=True,
        left_at=event.timestamp,
    )


def _on_tick(
    state: ReceptionState,
    event: Event,
    absence_timeout_s: float,
    effects: List[Effect],
) -> ReceptionState:
    if not state.pending_farewell:
        return state
    if event.timestamp - state.left_at < absence_timeout_s:
        return state  # 尚未满 10 秒。

    # 规则 3：送客到期时若仍在对话/会议中，则丢弃本次送客，结束后也不补发。
    if not state.busy:
        effects.extend(FAREWELL_EFFECTS)
    return replace(state, pending_farewell=False, left_at=None)

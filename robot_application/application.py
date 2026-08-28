from copy import deepcopy
from typing import Dict, List

from .models import Event, Effect
from .state import PersonState

# 如果事件没有 person_id，就用这个默认键
DEFAULT_PERSON_ID = "__default__"


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self._absence_timeout_s = float(absence_timeout_s)  # 离场多少秒后送客
        self._current_time = 0.0                            # 当前最新时间
        self._conversation_depth = 0                        # 对话嵌套层数
        self._meeting_depth = 0                             # 会议嵌套层数
        self._persons: Dict[str, PersonState] = {}          # 每个人的状态

    # 外部调用这个方法处理事件，返回本次新产生的效果列表
    def handle_event(self, event: Event) -> List[Effect]:
        if not isinstance(event, Event):
            return []

        # 保证时间不会倒退
        self._current_time = max(self._current_time, event.timestamp)

        # 根据事件类型分发到对应处理方法
        handler = {
            "PERSON_ENTERED": self._on_person_entered,
            "PERSON_LEFT": self._on_person_left,
            "CONVERSATION_STARTED": self._on_conversation_started,
            "CONVERSATION_ENDED": self._on_conversation_ended,
            "MEETING_STARTED": self._on_meeting_started,
            "MEETING_ENDED": self._on_meeting_ended,
            "TICK": self._on_tick,
        }.get(event.event_type)

        if handler is None:
            return []

        return handler(event)

    # 返回内部状态快照；用深拷贝，防止外部修改影响内部
    def snapshot(self):
        return deepcopy(
            {
                "absence_timeout_s": self._absence_timeout_s,
                "current_time": self._current_time,
                "conversation_depth": self._conversation_depth,
                "meeting_depth": self._meeting_depth,
                "persons": {
                    key: {
                        "present": state.present,
                        "greeted": state.greeted,
                        "departed_at": state.departed_at,
                        "departure_suppressed": state.departure_suppressed,
                    }
                    for key, state in self._persons.items()
                },
            }
        )

    # 是否处于对话或会议中
    @property
    def _is_busy(self) -> bool:
        return self._conversation_depth > 0 or self._meeting_depth > 0

    # 取人员键：有 person_id 用 person_id，没有就用默认键
    @staticmethod
    def _person_key(event: Event) -> str:
        return event.person_id if event.person_id is not None else DEFAULT_PERSON_ID

    # 有人进入
    def _on_person_entered(self, event: Event) -> List[Effect]:
        key = self._person_key(event)
        state = self._persons.get(key)

        if state is None:
            state = PersonState()
            self._persons[key] = state

        # 如果当前已经在场，说明是重复进入，不重复迎宾
        if state.present:
            return []

        # 如果之前离开过，但还没有完成离场确认，说明是短时间返回
        # 规则：离开不足 10 秒又返回，不送客，也不重复迎宾
        if state.departed_at is not None:
            state.present = True
            state.departed_at = None
            state.departure_suppressed = False
            return []

        # 这是一个新的接待过程
        state.present = True
        state.greeted = True

        # 如果正在对话或会议，就不能输出迎宾，结束后也不补发
        if self._is_busy:
            return []

        # 空闲时第一次进入：挥手 + 欢迎光临
        return [
            Effect(
                effect_type="ROBOT_ACTION",
                value="wave_hand",
                reason=f"idle_greeting:{key}",
            ),
            Effect(
                effect_type="SPEECH",
                value="欢迎光临",
                reason=f"idle_greeting:{key}",
            ),
        ]

    # 有人离开
    def _on_person_left(self, event: Event) -> List[Effect]:
        key = self._person_key(event)
        state = self._persons.get(key)

        if state is None:
            state = PersonState()
            self._persons[key] = state

        # 如果本来就不在场，忽略
        if not state.present:
            return []

        state.present = False
        state.departed_at = event.timestamp

        # 如果离开时正在对话或会议，标记为抑制送客
        state.departure_suppressed = self._is_busy

        # 注意：离开时本身不直接送客，要等 TICK
        return []

    # 对话开始
    def _on_conversation_started(self, event: Event) -> List[Effect]:
        self._conversation_depth += 1
        return []

    # 对话结束
    def _on_conversation_ended(self, event: Event) -> List[Effect]:
        if self._conversation_depth > 0:
            self._conversation_depth -= 1
        return []

    # 会议开始
    def _on_meeting_started(self, event: Event) -> List[Effect]:
        self._meeting_depth += 1
        return []

    # 会议结束
    def _on_meeting_ended(self, event: Event) -> List[Effect]:
        if self._meeting_depth > 0:
            self._meeting_depth -= 1
        return []

    # TICK：检查离场是否满 10 秒
    def _on_tick(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []

        # 遍历每个人的状态
        for key, state in list(self._persons.items()):
            # 如果还在场，或者没有记录离开时间，跳过
            if state.present or state.departed_at is None:
                continue

            # 离开时间还不够 10 秒，跳过
            elapsed = self._current_time - state.departed_at
            if elapsed < self._absence_timeout_s:
                continue

            # 如果离开时或当前 TICK 时正在对话/会议，不送客，并且不补发
            if self._is_busy or state.departure_suppressed:
                self._persons[key] = PersonState()
                continue

            # 离开满 10 秒，送客一次
            effects.append(
                Effect(
                    effect_type="FAREWELL",
                    value="goodbye",
                    reason=f"departure_confirmed:{key}",
                )
            )

            # 完成离场确认，重置状态，方便下次重新迎宾
            self._persons[key] = PersonState()

        return effects
    
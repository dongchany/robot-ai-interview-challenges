# robot_application/application.py
"""迎宾机器人核心业务：状态机 + 事件驱动。

约定：
- handle_event() 只返回“本次事件新产生”的效果；
- 对话 / 会议期间抑制的迎宾与送客一律不补发；
- 同一接待过程只迎宾一次、一次离场只送客一次；
- 离开不足 absence_timeout_s 返回：不送客也不重复迎宾；
- 完成离场确认（送客）后再次进入视为新的接待过程。
"""
import copy
from typing import Dict, List, Optional

from .models import Event, Effect
from .state import (
    PersonState,
    IDLE, CONVERSING, MEETING,
    PRESENT, LEFT_PENDING, ABSENT,
)

# 效果契约（对外可依赖）
EFFECT_ROBOT_ACTION = "ROBOT_ACTION"
EFFECT_SPEECH = "SPEECH"
ACTION_WAVE_HAND = "wave_hand"
SPEECH_WELCOME = "欢迎光临"
SPEECH_FAREWELL = "欢迎再来"


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        # 所有可变状态都归本实例所有，无任何全局可变状态
        self._absence_timeout_s = absence_timeout_s
        self._people: Dict[Optional[str], PersonState] = {}
        # 全局接待状态：由对话 / 会议两个开关组合表达 IDLE / CONVERSING / MEETING
        self._conversation_active = False
        self._meeting_active = False

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------
    def handle_event(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []
        et = event.event_type
        if et == "PERSON_ENTERED":
            effects = self._on_person_entered(event)
        elif et == "PERSON_LEFT":
            self._on_person_left(event)
        elif et == "CONVERSATION_STARTED":
            self._conversation_active = True
        elif et == "CONVERSATION_ENDED":
            self._conversation_active = False
        elif et == "MEETING_STARTED":
            self._meeting_active = True
        elif et == "MEETING_ENDED":
            self._meeting_active = False
        elif et == "TICK":
            effects = self._on_tick(event)
        # 未识别的事件类型：忽略（返回空列表）
        return effects

    def snapshot(self):
        """返回当前状态深拷贝，外部修改返回对象不影响内部状态。"""
        return copy.deepcopy({
            "people": self._people,
            "mode": self._mode(),
            "conversation_active": self._conversation_active,
            "meeting_active": self._meeting_active,
        })

    # ------------------------------------------------------------------
    # 内部逻辑
    # ------------------------------------------------------------------
    def _person(self, person_id: Optional[str]) -> PersonState:
        """获取（必要时创建）某人的状态记录。"""
        st = self._people.get(person_id)
        if st is None:
            st = PersonState()
            self._people[person_id] = st
        return st

    def _mode(self) -> str:
        """全局接待状态（对应 PLAN 状态机：IDLE / CONVERSING / MEETING）。"""
        if self._meeting_active:
            return MEETING
        if self._conversation_active:
            return CONVERSING
        return IDLE

    def _busy(self) -> bool:
        """非空闲（对话或会议进行中）：此时迎宾 / 送客 / 动作一律抑制。"""
        return self._mode() != IDLE

    def _on_person_entered(self, event: Event) -> List[Effect]:
        person = self._person(event.person_id)

        if person.presence == PRESENT:
            # 同一次持续在场期间：不重复迎宾
            return []

        if person.presence == LEFT_PENDING:
            # 离开不足超时时间又返回：不送客、不重复迎宾
            person.presence = PRESENT
            person.greeting_settled = True
            person.left_since = None
            return []

        # 全新进入（ABSENT）
        person.presence = PRESENT
        person.greeting_settled = True
        if self._busy():
            # 对话 / 会议期间进入：不迎宾，且之后不补发
            return []

        return [
            Effect(EFFECT_ROBOT_ACTION, ACTION_WAVE_HAND, "空闲时检测到人员进入，执行迎宾动作"),
            Effect(EFFECT_SPEECH, SPEECH_WELCOME, "迎宾问候"),
        ]

    def _on_person_left(self, event: Event) -> None:
        person = self._person(event.person_id)
        if person.presence != PRESENT:
            return  # 不在场 / 已确认离场：忽略

        if self._busy():
            # 对话 / 会议期间离开：不送客，且不补发 → 直接视为离场已确认
            person.presence = ABSENT
            person.greeting_settled = False
            person.left_since = None
            return

        # 空闲时离开：进入等待超时确认阶段
        person.presence = LEFT_PENDING
        person.left_since = event.timestamp

    def _on_tick(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []
        for person in self._people.values():
            if person.presence != LEFT_PENDING:
                continue
            if event.timestamp - person.left_since < self._absence_timeout_s:
                continue  # 尚未满 10 秒

            if self._busy():
                # 超时点恰逢对话 / 会议：不送客，且不补发 → 直接确认离场
                person.presence = ABSENT
                person.greeting_settled = False
                person.left_since = None
                continue

            # 空闲且超时：送客一次，并完成离场确认
            effects.extend([
                Effect(EFFECT_ROBOT_ACTION, ACTION_WAVE_HAND, "人员离开超过超时阈值，执行送客动作"),
                Effect(EFFECT_SPEECH, SPEECH_FAREWELL, "送客问候"),
            ])
            person.presence = ABSENT
            person.greeting_settled = False
            person.left_since = None
        return effects

# -*- coding: utf-8 -*-
"""RobotApplication：对外门面。

谁拥有什么：
- 本类不拥有业务状态，只组合 PresenceRegistry（人员状态）与
  InteractionGate（对话/会议抑制），并负责事件分发与 snapshot 组装。
- 未来接入 VIP / RAG / ROS 2 时，通过替换 policy、增加观察者或
  在此处追加端口（port）扩展，而不是把逻辑堆进本类（详见 ARCHITECTURE.md）。
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple

from . import models
from .interaction import InteractionGate
from .models import Effect, Event
from .policy import farewell_effects, greet_effects
from .presence import PresenceRegistry, PresenceState


@dataclass(frozen=True)
class PersonSnapshot:
    """单人状态的只读视图。"""

    person_id: Optional[str]
    state: str          # "ABSENT" / "PRESENT" / "LEFT_PENDING"
    welcomed: bool
    left_at: Optional[float]


@dataclass(frozen=True)
class ApplicationSnapshot:
    """应用整体状态的只读视图（不可变，外部修改不影响内部）。"""

    absence_timeout_s: float
    suppressed: bool            # 当前是否处于对话/会议抑制窗口
    suppression_depth: int      # 嵌套的对话/会议层数
    persons: Tuple[PersonSnapshot, ...]


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0) -> None:
        if absence_timeout_s < 0:
            raise ValueError("absence_timeout_s 不能为负")
        self._absence_timeout_s = absence_timeout_s
        self._presence = PresenceRegistry()
        self._gate = InteractionGate()

    # ------------------------------------------------------------------
    # 属性
    # ------------------------------------------------------------------
    @property
    def absence_timeout_s(self) -> float:
        return self._absence_timeout_s

    # ------------------------------------------------------------------
    # 事件入口
    # ------------------------------------------------------------------
    def handle_event(self, event: Event) -> List[Effect]:
        """处理一个事件，只返回本次事件新产生的效果。"""
        if event.event_type == models.PERSON_ENTERED:
            return self._on_person_entered(event)

        if event.event_type == models.PERSON_LEFT:
            self._presence.leave(event.person_id, event.timestamp)
            return []

        if event.event_type == models.TICK:
            return self._on_tick(event)

        if event.event_type in models.SUPPRESSION_OPEN_EVENTS:
            self._gate.open()
            return []

        if event.event_type in models.SUPPRESSION_CLOSE_EVENTS:
            self._gate.close()
            return []

        raise ValueError(f"未知事件类型: {event.event_type!r}")

    # ------------------------------------------------------------------
    # 内部：各事件语义
    # ------------------------------------------------------------------
    def _on_person_entered(self, event: Event) -> List[Effect]:
        is_new_visit = self._presence.enter(event.person_id)

        # 只有"全新接待开始"且不在抑制窗口内才迎宾。
        # 重复进入 / 10 秒内返回 / 抑制期间进入：一律不迎宾，且之后不补发。
        if is_new_visit and not self._gate.suppressed:
            self._presence.mark_welcomed(event.person_id)
            return greet_effects(event.person_id, event.timestamp)
        return []

    def _on_tick(self, event: Event) -> List[Effect]:
        effects: List[Effect] = []
        for person in self._presence.pending_departures(
            event.timestamp, self._absence_timeout_s
        ):
            # 离场确认无论如何都完成（状态先归位）……
            self._presence.confirm_departed(person.person_id)
            # ……但抑制窗口内不送客，之后也不补发。
            if not self._gate.suppressed:
                effects.extend(farewell_effects(person.person_id, event.timestamp))
        return effects

    # ------------------------------------------------------------------
    # 快照
    # ------------------------------------------------------------------
    def snapshot(self) -> ApplicationSnapshot:
        persons = tuple(
            PersonSnapshot(
                person_id=p.person_id,
                state=p.state.value,
                welcomed=p.welcomed,
                left_at=p.left_at,
            )
            for p in self._presence.all_persons()
        )
        return ApplicationSnapshot(
            absence_timeout_s=self._absence_timeout_s,
            suppressed=self._gate.suppressed,
            suppression_depth=self._gate.depth,
            persons=persons,
        )

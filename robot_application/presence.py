# -*- coding: utf-8 -*-
"""人员在场状态机（PresenceRegistry）。

谁拥有什么：
- 本模块拥有每个人的在场 / 离场状态、离场计时与去重（welcomed）。
- 本模块不做效果输出，只暴露"发生了什么转移"，效果生成交给 policy。

单人状态机：
    ABSENT --PERSON_ENTERED--> PRESENT --PERSON_LEFT--> LEFT_PENDING
       ^                        ^   │                       │
       │                        │   └─ <10s 再次 ENTER      │ TICK 且离开 >= timeout
       │                        │      （返回，不算新接待）    │
       └────────────────────────┴───────────────────────────┘
                         离场确认完成，回到 ABSENT
"""
from enum import Enum
from typing import Dict, List, Optional


class PresenceState(Enum):
    ABSENT = "ABSENT"            # 不在场：下一次进入是全新接待
    PRESENT = "PRESENT"          # 在场（同一次持续在场期间不重复迎宾）
    LEFT_PENDING = "LEFT_PENDING"  # 已离开，等待 timeout 确认


class PersonState:
    """单个人员的可变内部状态（仅 PresenceRegistry 内部使用）。"""

    __slots__ = ("person_id", "state", "welcomed", "left_at")

    def __init__(self, person_id: Optional[str]) -> None:
        self.person_id = person_id
        self.state = PresenceState.ABSENT
        self.welcomed = False          # 本次接待周期内是否已迎宾（用于去重/展示）
        self.left_at: Optional[float] = None  # 最近一次离开的时间戳


class PresenceRegistry:
    """按 person_id 维护人员状态表。person_id 为 None 视为同一"匿名人员"。"""

    def __init__(self) -> None:
        self._persons: Dict[Optional[str], PersonState] = {}

    # ------------------------------------------------------------------
    def get_or_create(self, person_id: Optional[str]) -> PersonState:
        person = self._persons.get(person_id)
        if person is None:
            person = PersonState(person_id)
            self._persons[person_id] = person
        return person

    def all_persons(self) -> List[PersonState]:
        return list(self._persons.values())

    # ------------------------------------------------------------------
    def enter(self, person_id: Optional[str]) -> bool:
        """处理 PERSON_ENTERED。

        返回 True 表示这是一次"全新接待的开始"（ABSENT -> PRESENT），
        返回 False 表示重复进入或 10 秒内返回（同一次持续在场延续）。
        """
        person = self.get_or_create(person_id)
        if person.state is PresenceState.ABSENT:
            person.state = PresenceState.PRESENT
            person.left_at = None
            person.welcomed = False
            return True
        # PRESENT：重复进入；LEFT_PENDING：短暂离开后返回。
        # 两种情况都只恢复在场，不开启新接待。
        person.state = PresenceState.PRESENT
        person.left_at = None
        return False

    def leave(self, person_id: Optional[str], timestamp: float) -> None:
        """处理 PERSON_LEFT：只有当前在场才记录离开并重新计时。"""
        person = self.get_or_create(person_id)
        if person.state is PresenceState.PRESENT:
            person.state = PresenceState.LEFT_PENDING
            person.left_at = timestamp
        # ABSENT / LEFT_PENDING 下的离开事件：忽略，保留原计时。

    def confirm_departed(self, person_id: Optional[str]) -> None:
        """离场确认完成：回到 ABSENT，迎宾标志复位（下次进入是新接待）。"""
        person = self.get_or_create(person_id)
        person.state = PresenceState.ABSENT
        person.welcomed = False
        person.left_at = None

    def mark_welcomed(self, person_id: Optional[str]) -> None:
        person = self.get_or_create(person_id)
        person.welcomed = True

    # ------------------------------------------------------------------
    def pending_departures(self, now: float, timeout: float) -> List[PersonState]:
        """返回已离开且离开时长 >= timeout 的人员（等待 Application 确认）。"""
        return [
            p
            for p in self._persons.values()
            if p.state is PresenceState.LEFT_PENDING
            and p.left_at is not None
            and (now - p.left_at) >= timeout
        ]

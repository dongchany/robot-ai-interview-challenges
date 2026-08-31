from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from robot_application.models import Effect


@dataclass(frozen=True)
class ApplicationSnapshot:
    presence_present: bool
    presence_left_at: Optional[float]
    greeted: bool
    farewelled: bool
    in_conversation: bool
    in_meeting: bool
    absence_timeout_s: float


def build_greeting_effects() -> list[Effect]:
    return [
        Effect(
            effect_type="ROBOT_ACTION",
            value="wave_hand",
            reason="person_entered_while_idle",
        ),
        Effect(
            effect_type="SPEECH",
            value="欢迎光临",
            reason="person_entered_while_idle",
        ),
    ]


def build_farewell_effects() -> list[Effect]:
    return [
        Effect(
            effect_type="ROBOT_ACTION",
            value="see_off",
            reason="person_absent_timeout",
        ),
        Effect(
            effect_type="SPEECH",
            value="慢走，欢迎再次光临",
            reason="person_absent_timeout",
        ),
    ]

# robot_application/state.py
"""内部状态类型。

只有本文件与 application.py 知道状态的存在；
models.py 以及任何外部调用方都不接触这里的可变状态。
"""
from dataclasses import dataclass
from typing import Optional

# 全局接待状态（对应 PLAN 状态机：空闲 / 对话中 / 会议中）
IDLE = "idle"                # 空闲：无对话、无会议
CONVERSING = "conversing"    # 对话中
MEETING = "meeting"          # 会议中

# 人员在场状态（对应 PLAN 状态机：有人 / 已离开待确认；另含"不在场"作为初始态）
PRESENT = "present"          # 有人（在场）
LEFT_PENDING = "left_pending"  # 已离开待确认，等待超时（absence_timeout_s）
ABSENT = "absent"            # 不在场（从未出现 / 已确认离场）


@dataclass
class PersonState:
    """按 person_id 维护的单人接待状态。"""

    presence: str = ABSENT
    # 本次接待过程“迎宾是否已定案”：
    #   True  = 已迎宾，或处于对话/会议期间被抑制（之后不补发）
    #   False = 尚未定案（仅用于全新接待过程的起点）
    greeting_settled: bool = False
    # 离开时间戳，仅 presence == LEFT_PENDING 时有意义
    left_since: Optional[float] = None

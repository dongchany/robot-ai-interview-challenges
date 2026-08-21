"""接待状态：唯一的、不可变的状态容器。

状态是 frozen dataclass，任何一次转换都不原地修改，而是通过
``dataclasses.replace`` 产生一个新对象。这天然满足两条约束：

1. 不使用全局可变状态 —— 状态只存在于 ``RobotApplication`` 实例内；
2. ``snapshot()`` 隔离 —— 返回的冻结对象无法被外部修改从而影响内部状态。
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ReceptionState:
    """拥有人、对话、会议、计时与去重状态。

    - ``person_present``  是否有人在场 —— 用于迎宾去重（规则 2）。
    - ``pending_farewell`` 是否欠一次送客 —— 用于送客去重（规则 4）。
    - ``left_at``         离场时间戳 —— 用于 10 秒计时。
    - ``conversation`` / ``meeting`` 抑制标志（规则 3）。
    """

    person_present: bool = False
    pending_farewell: bool = False
    left_at: Optional[float] = None
    conversation: bool = False
    meeting: bool = False

    @property
    def busy(self) -> bool:
        """对话或会议进行中时，抑制一切迎宾/送客/动作输出。"""
        return self.conversation or self.meeting

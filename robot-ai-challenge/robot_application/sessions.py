"""单人会话模型。

职责边界：
- 只保存单个人员当前接待周期的状态字段；
- 不接收事件、不输出效果，状态如何流转由 application 决定；
- 一个人物只对应一个 Session，直到"完整离场（送客）"后新建。
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PersonSession:
    person_id: str
    present: bool = False            # 当前是否在场
    welcomed: bool = False           # 本次接待周期是否已（尝试）迎宾
    leave_ts: Optional[float] = None # 待确认离场的时间戳（None=不在送客计时）
    farewell_sent: bool = False      # 本次接待周期是否已送客

    @property
    def awaiting_farewell(self) -> bool:
        return self.leave_ts is not None

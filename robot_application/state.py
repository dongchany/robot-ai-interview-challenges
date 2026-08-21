"""接待状态：集中存放迎宾应用的可变状态，并提供隔离快照。

本模块只负责“保存什么状态”，不包含任何事件处理或业务规则。
状态与规则分离，便于明确“谁拥有状态”这一边界。
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class ReceptionState:
    person_present: bool = False          # 人员当前是否在场
    greeted: bool = False                 # 本轮接待是否已迎宾（含被抑制的迎宾）
    in_conversation: bool = False         # 是否处于对话中
    in_meeting: bool = False              # 是否处于会议中
    absent_since: Optional[float] = None  # 本次离场起始时间；未离场或已确认送客时为 None
    farewell_sent: bool = False           # 本次离场是否已完成送客（含被抑制的送客）

    def snapshot(self) -> dict:
        """返回一份与内部状态无共享引用的快照。

        所有字段均为不可变基本类型（bool/float/None），返回新 dict 即可保证
        外部对快照的任何修改（增删键、改值）都不会影响内部状态。
        """
        return {
            "person_present": self.person_present,
            "greeted": self.greeted,
            "in_conversation": self.in_conversation,
            "in_meeting": self.in_meeting,
            "absent_since": self.absent_since,
            "farewell_sent": self.farewell_sent,
        }

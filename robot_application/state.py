from dataclasses import dataclass
from typing import Optional


@dataclass
class RobotState:
    """
    机器人当前业务状态

    注意：
    这里只保存业务状态，
    不保存 ROS2、摄像头、硬件信息。
    """

    # 当前是否有人在场
    person_present: bool = False

    # 当前人员ID
    person_id: Optional[str] = None

    # 当前这一次接待是否已经欢迎
    welcomed: bool = False


    # 是否正在对话
    conversation_active: bool = False

    # 是否正在会议
    meeting_active: bool = False


    # 人员离开的时间
    # None 表示没有进入离场等待
    left_timestamp: Optional[float] = None


    # 是否已经完成送客
    goodbye_sent: bool = False
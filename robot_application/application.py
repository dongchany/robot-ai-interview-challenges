import copy

from robot_application.models import Event, Effect
from robot_application.state import RobotState


class RobotApplication:
    """
    机器人迎宾应用核心类

    职责：
    - 接收事件
    - 管理业务状态
    - 产生机器人效果

    不负责：
    - ROS2通信
    - 硬件控制
    - 摄像头识别
    """


    def __init__(self, absence_timeout_s: float = 10.0):
        """
        初始化机器人应用

        absence_timeout_s:
            离开多少秒后触发送客
        """

        self.absence_timeout_s = absence_timeout_s

        # 内部状态
        self._state = RobotState()



    def handle_event(self, event: Event) -> list[Effect]:
        """
        处理单个事件

        注意：
        返回值只包含本次事件产生的新效果。
        不返回历史效果。
        """

        effects = []


        if event.event_type == "PERSON_ENTERED":

            effects.extend(
                self._handle_person_entered(event)
            )


        elif event.event_type == "PERSON_LEFT":

            effects.extend(
                self._handle_person_left(event)
            )


        elif event.event_type == "TICK":

            effects.extend(
                self._handle_tick(event)
            )


        elif event.event_type == "CONVERSATION_STARTED":

            self._state.conversation_active = True


        elif event.event_type == "CONVERSATION_ENDED":

            self._state.conversation_active = False


        elif event.event_type == "MEETING_STARTED":

            self._state.meeting_active = True


        elif event.event_type == "MEETING_ENDED":

            self._state.meeting_active = False


        return effects



    def _handle_person_entered(
            self,
            event: Event
    ) -> list[Effect]:
        """
        处理人员进入事件
        """

        effects = []


        # 如果之前正在等待离场确认
        # 说明人员短暂离开后又回来
        #
        # 规则：
        # 不送客
        # 不重复欢迎

        if self._state.left_timestamp is not None:

            self._state.left_timestamp = None
            self._state.goodbye_sent = False



        self._state.person_present = True
        self._state.person_id = event.person_id



        # 对话或者会议期间禁止机器人动作

        blocked = (
            self._state.conversation_active
            or self._state.meeting_active
        )


        # 同一次持续在场期间只欢迎一次

        if (
            not self._state.welcomed
            and not blocked
        ):

            effects.append(
                Effect(
                    effect_type="ROBOT_ACTION",
                    value="wave_hand",
                    reason="welcome_person"
                )
            )


            effects.append(
                Effect(
                    effect_type="SPEECH",
                    value="欢迎光临",
                    reason="welcome_person"
                )
            )


            self._state.welcomed = True



        return effects




    def _handle_person_left(
            self,
            event: Event
    ) -> list[Effect]:
        """
        处理离开事件

        不立即送客。
        只记录离开时间，
        等待TICK确认。
        """

        self._state.person_present = False

        self._state.left_timestamp = event.timestamp

        return []





    def _handle_tick(
            self,
            event: Event
    ) -> list[Effect]:
        """
        时间检查事件

        判断是否离开超过10秒。
        """

        effects = []


        # 没有人离开等待，不处理

        if self._state.left_timestamp is None:
            return effects



        # 已经送客，不重复发送

        if self._state.goodbye_sent:
            return effects



        absence_time = (
            event.timestamp
            -
            self._state.left_timestamp
        )


        if absence_time >= self.absence_timeout_s:


            effects.append(
                Effect(
                    effect_type="ROBOT_ACTION",
                    value="goodbye",
                    reason="person_left_timeout"
                )
            )


            self._state.goodbye_sent = True


            # 完成离场确认
            #
            # 下一次进入视为新的接待流程

            self._state.welcomed = False



        return effects




    def snapshot(self):
        """
        返回当前状态快照

        使用deepcopy保证：
        外部修改snapshot不会影响内部状态。
        """

        return copy.deepcopy(self._state)
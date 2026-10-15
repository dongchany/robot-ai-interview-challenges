from .models import Effect, Event, State


class RobotApplication:

    def __init__(self, absence_timeout_s: float = 10.0):

        self.state = State.IDLE

        self.person_id = None

        self.last_leave_time = None

        self.absence_timeout_s = absence_timeout_s

        self._conversation_active = False

    def handle_event(self, event: Event) -> list[Effect]:

        effects = []

        # 人进入
        if event.event_type == "PERSON_ENTERED":

            # 空闲状态，新人进入
            if self.state == State.IDLE:

                self.person_id = event.person_id

                if self._conversation_active:

                    self.state = State.CONVERSATION

                else:

                    self.state = State.GREETING

                    effects.extend(
                        [
                            Effect(
                                effect_type="ROBOT_ACTION",
                                value="wave_hand",
                                reason="person entered"
                            ),
                            Effect(
                                effect_type="WELCOME",
                                value="欢迎光临",
                                reason="person entered"
                            )
                        ]
                    )

            # 短暂离开后回来
            elif self.state == State.WAITING_GOODBYE:

                self.person_id = event.person_id

                self.state = State.GREETING

                self.last_leave_time = None

        # 开始聊天
        elif event.event_type == "CONVERSATION_STARTED":

            self._conversation_active = True

            if self.state == State.GREETING:

                self.state = State.CONVERSATION

            elif self.state == State.WAITING_GOODBYE:

                # 对话期间取消待发送的送客，结束后不补发
                self.state = State.IDLE

                self.person_id = None

                self.last_leave_time = None

        # 结束聊天
        elif event.event_type == "CONVERSATION_ENDED":

            self._conversation_active = False

            if self.state == State.CONVERSATION:

                self.state = State.GREETING

        # 人离开
        elif event.event_type == "PERSON_LEFT":

            if self.state == State.CONVERSATION and self._conversation_active:

                # 对话期间不送客，结束后也不补发
                self.state = State.IDLE

                self.person_id = None

                self.last_leave_time = None

            elif self.state == State.GREETING:

                self.state = State.WAITING_GOODBYE

                self.last_leave_time = event.timestamp

        # 时间推进
        elif event.event_type == "TICK":

            if self.state == State.WAITING_GOODBYE:

                if (
                    self.last_leave_time is not None
                    and event.timestamp - self.last_leave_time
                    >= self.absence_timeout_s
                ):

                    effects.append(
                        Effect(
                            effect_type="GOODBYE",
                            value="",
                            reason="person left timeout"
                        )
                    )

                    self.state = State.IDLE

                    self.person_id = None

                    self.last_leave_time = None

        return effects

    def snapshot(self):

        return {
            "state": self.state,
            "person_id": self.person_id,
            "last_leave_time": self.last_leave_time
        }

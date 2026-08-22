import copy
from dataclasses import dataclass
from typing import Optional, List, Dict
from .models import Event, Effect


@dataclass
class PersonState:
    # 人员状态
    status: str  # "idle" / "present" / "left_pending"
    enter_timestamp: Optional[float] = None
    leave_timestamp: Optional[float] = None
    greeted: bool = False  # 是否已经迎宾
    farewelled: bool = False  # 是否已经送客


class RobotApplication:
    def __init__(self, absence_timeout_s: float = 10.0):
        self.absence_timeout_s = absence_timeout_s
        self.person_states: Dict[str, PersonState] = dict()
        # 全局抑制标记：对话/会议任意一个激活就抑制动作输出
        self.in_conversation: bool = False
        self.in_meeting: bool = False

    def _get_or_create_person(self, person_id: str) -> PersonState:
        if person_id not in self.person_states:
            self.person_states[person_id] = PersonState(status="idle")
        return self.person_states[person_id]

    def handle_event(self, event: Event) -> List[Effect]:
        """处理单条事件，仅返回本次产生的Effect列表"""
        effects: List[Effect] = []
        et = event.event_type
        ts = event.timestamp
        pid = event.person_id

        # ========== 全局会话/会议事件：只更新标记，不return，继续往下更新状态 ==========
        if et == "CONVERSATION_STARTED":
            self.in_conversation = True
            return effects
        if et == "CONVERSATION_ENDED":
            self.in_conversation = False
            return effects
        if et == "MEETING_STARTED":
            self.in_meeting = True
            return effects
        if et == "MEETING_ENDED":
            self.in_meeting = False
            return effects

        suppress_output = self.in_conversation or self.in_meeting

        # ========== 人员相关事件，必须有person_id ==========
        if pid is None:
            return effects

        p_state = self._get_or_create_person(pid)

        if et == "PERSON_ENTERED":
            # 人员进入
            if p_state.status == "left_pending":
                # 离开倒计时阶段返回：恢复在场，不清greeted，不迎宾，不送客
                p_state.status = "present"
                p_state.leave_timestamp = None
            elif p_state.status in ("idle", "present"):
                p_state.status = "present"
                p_state.enter_timestamp = ts
                # 同一次在场没有迎宾过，执行迎宾
                if not p_state.greeted:
                    p_state.greeted = True
                    if not suppress_output:
                        effects.append(
                            Effect(
                                effect_type="wave_hand",
                                value="欢迎光临",
                                reason="空闲状态，人员首次进入，执行迎宾"
                            )
                        )

        elif et == "PERSON_LEFT":
            # 人员离开，进入待送客倒计时状态，不立刻送客，交给TICK
            if p_state.status == "present":
                p_state.status = "left_pending"
                p_state.leave_timestamp = ts

        elif et == "TICK":
            # TICK驱动送客判断
            if p_state.status == "left_pending":
                leave_ts = p_state.leave_timestamp
                if leave_ts is not None:
                    delta = ts - leave_ts
                    if delta >= self.absence_timeout_s and not p_state.farewelled:
                        p_state.farewelled = True
                        p_state.status = "idle"
                        # ✅关键修复：送客完成重置greeted标记，下次进入可以重新迎宾
                        p_state.greeted = False
                        if not suppress_output:
                            effects.append(
                                Effect(
                                    effect_type="say_goodbye",
                                    value="慢走欢迎下次光临",
                                    reason="人员离开满超时时间，执行送客"
                                )
                            )

        return effects

    def snapshot(self):
        """返回深度拷贝快照，外部修改不影响内部状态"""
        return copy.deepcopy(
            {
                "absence_timeout_s": self.absence_timeout_s,
                "person_states": self.person_states,
                "in_conversation": self.in_conversation,
                "in_meeting": self.in_meeting,
            }
        )

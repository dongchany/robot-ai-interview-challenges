import pytest
from robot_application.models import Event, Effect
from robot_application.application import RobotApplication


def make_effect(effect_type: str, value: str, reason: str) -> Effect:
    return Effect(effect_type, value, reason)


# ── 辅助函数 ──────────────────────────────────────────────────

def apply_events(app: RobotApplication, events: list[Event]) -> list[list[Effect]]:
    """依次发送事件，返回每次的结果列表。"""
    return [app.handle_event(e) for e in events]


# ═══════════════════════════════════════════════════════════════
# 1. 首次迎宾与重复进入
# ═══════════════════════════════════════════════════════════════

class TestFirstGreeting:
    def test_first_person_enter_greets(self):
        app = RobotApplication()
        effects = app.handle_event(Event("PERSON_ENTERED", 0.0))
        assert effects == [
            make_effect("ROBOT_ACTION", "wave_hand", "greeting"),
            make_effect("SPEECH", "欢迎光临", "greeting"),
        ]

    def test_second_person_enter_no_greet(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        effects = app.handle_event(Event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_multiple_enter_no_repeat(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        for t in [1.0, 2.0, 3.0]:
            effects = app.handle_event(Event("PERSON_ENTERED", t))
            assert effects == []


# ═══════════════════════════════════════════════════════════════
# 2. 对话和会议抑制
# ═══════════════════════════════════════════════════════════════

class TestConversationSuppression:
    def test_enter_during_conversation_no_greet(self):
        app = RobotApplication()
        app.handle_event(Event("CONVERSATION_STARTED", 0.0))
        effects = app.handle_event(Event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_no_retroactive_greet_after_conversation(self):
        app = RobotApplication()
        app.handle_event(Event("CONVERSATION_STARTED", 0.0))
        app.handle_event(Event("PERSON_ENTERED", 1.0))
        effects = app.handle_event(Event("CONVERSATION_ENDED", 2.0))
        assert effects == []  # 不补发

    def test_meeting_suppression(self):
        app = RobotApplication()
        app.handle_event(Event("MEETING_STARTED", 0.0))
        effects = app.handle_event(Event("PERSON_ENTERED", 1.0))
        assert effects == []

    def test_tick_during_conversation_no_farewell(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("CONVERSATION_STARTED", 1.0))
        app.handle_event(Event("PERSON_LEFT", 2.0))
        effects = app.handle_event(Event("TICK", 14.0))
        assert effects == []  # 对话中不送客

    def test_farewell_after_conversation_ends(self):
        """对话结束后，TICK 到达且满 10 秒，正常送客。"""
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        app.handle_event(Event("CONVERSATION_STARTED", 6.0))
        app.handle_event(Event("CONVERSATION_ENDED", 8.0))
        # TICK 在 16.0，距离开 11 秒，对话已结束
        effects = app.handle_event(Event("TICK", 16.0))
        assert effects == [make_effect("SPEECH", "再见", "farewell")]


# ═══════════════════════════════════════════════════════════════
# 3. 离场 10 秒及只送客一次
# ═══════════════════════════════════════════════════════════════

class TestDepartureFarewell:
    def test_farewell_after_10_seconds(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        # 9.9 秒后 → 不够
        assert app.handle_event(Event("TICK", 14.9)) == []
        # 10 秒后 → 送客
        assert app.handle_event(Event("TICK", 15.0)) == [
            make_effect("SPEECH", "再见", "farewell")
        ]

    def test_farewell_only_once(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        app.handle_event(Event("TICK", 15.0))
        # 第二次 TICK → 不再送客
        assert app.handle_event(Event("TICK", 16.0)) == []
        assert app.handle_event(Event("TICK", 20.0)) == []

    def test_no_farewell_before_timeout(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        assert app.handle_event(Event("TICK", 14.0)) == []


# ═══════════════════════════════════════════════════════════════
# 4. 短暂离开后返回
# ═══════════════════════════════════════════════════════════════

class TestBriefReturn:
    def test_leave_and_return_no_farewell_no_greet(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        # 5 秒后返回
        effects = app.handle_event(Event("PERSON_ENTERED", 7.0))
        assert effects == []  # 不送客，也不重复迎宾
        # TICK 到达，但人在场，不送客
        assert app.handle_event(Event("TICK", 16.0)) == []

    def test_leave_briefly_return_then_leave_again_farewell(self):
        """短暂离开返回后，再次离开满 10 秒应正常送客。"""
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        app.handle_event(Event("PERSON_ENTERED", 7.0))  # 返回
        app.handle_event(Event("PERSON_LEFT", 10.0))
        effects = app.handle_event(Event("TICK", 20.0))
        assert effects == [make_effect("SPEECH", "再见", "farewell")]


# ═══════════════════════════════════════════════════════════════
# 5. 完整离场后再次进入
# ═══════════════════════════════════════════════════════════════

class TestFullDepartureReentry:
    def test_reentry_after_farewell_greets_again(self):
        app = RobotApplication()
        # 第一次接待
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        app.handle_event(Event("TICK", 15.0))  # 送客
        # 第二次进入 → 新接待
        effects = app.handle_event(Event("PERSON_ENTERED", 20.0))
        assert effects == [
            make_effect("ROBOT_ACTION", "wave_hand", "greeting"),
            make_effect("SPEECH", "欢迎光临", "greeting"),
        ]


# ═══════════════════════════════════════════════════════════════
# 6. 文档表格场景（端到端）
# ═══════════════════════════════════════════════════════════════

class TestTableScenario:
    def test_table_scenario(self):
        app = RobotApplication(absence_timeout_s=10.0)

        # t=0: 首次进入 → 挥手 + 欢迎
        assert app.handle_event(Event("PERSON_ENTERED", 0.0)) == [
            make_effect("ROBOT_ACTION", "wave_hand", "greeting"),
            make_effect("SPEECH", "欢迎光临", "greeting"),
        ]

        # t=1: 重复进入 → 无
        assert app.handle_event(Event("PERSON_ENTERED", 1.0)) == []

        # t=2: 对话开始 → 无
        assert app.handle_event(Event("CONVERSATION_STARTED", 2.0)) == []

        # t=3: 对话中进入 → 无
        assert app.handle_event(Event("PERSON_ENTERED", 3.0)) == []

        # t=4: 对话结束 → 无
        assert app.handle_event(Event("CONVERSATION_ENDED", 4.0)) == []

        # t=5: 离开 → 无
        assert app.handle_event(Event("PERSON_LEFT", 5.0)) == []

        # t=14: TICK 不足 10 秒 → 无
        assert app.handle_event(Event("TICK", 14.0)) == []

        # t=15: TICK 满 10 秒 → 送客一次
        assert app.handle_event(Event("TICK", 15.0)) == [
            make_effect("SPEECH", "再见", "farewell")
        ]

        # t=16: TICK → 无
        assert app.handle_event(Event("TICK", 16.0)) == []

        # t=20: 再次进入 → 挥手 + 欢迎
        assert app.handle_event(Event("PERSON_ENTERED", 20.0)) == [
            make_effect("ROBOT_ACTION", "wave_hand", "greeting"),
            make_effect("SPEECH", "欢迎光临", "greeting"),
        ]


# ═══════════════════════════════════════════════════════════════
# 7. snapshot() 隔离
# ═══════════════════════════════════════════════════════════════

class TestSnapshot:
    def test_snapshot_returns_current_state(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        s = app.snapshot()
        assert s["person_present"] is True
        assert s["has_greeted"] is True
        assert s["is_busy"] is False
        assert s["left_at"] is None
        assert s["has_sent_farewell"] is False

    def test_snapshot_modification_does_not_affect_internal(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        s = app.snapshot()
        s["person_present"] = False
        s["has_greeted"] = False
        # 内部状态不受影响
        s2 = app.snapshot()
        assert s2["person_present"] is True
        assert s2["has_greeted"] is True

    def test_snapshot_after_farewell(self):
        app = RobotApplication()
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 5.0))
        app.handle_event(Event("TICK", 15.0))
        s = app.snapshot()
        assert s["has_sent_farewell"] is True
        assert s["has_greeted"] is False  # 已重置


# ═══════════════════════════════════════════════════════════════
# 8. 边界 / 额外场景
# ═══════════════════════════════════════════════════════════════

class TestEdgeCases:
    def test_tick_when_no_one_ever_present(self):
        app = RobotApplication()
        assert app.handle_event(Event("TICK", 10.0)) == []

    def test_leave_without_enter(self):
        app = RobotApplication()
        assert app.handle_event(Event("PERSON_LEFT", 5.0)) == []

    def test_conversation_without_person(self):
        app = RobotApplication()
        assert app.handle_event(Event("CONVERSATION_STARTED", 0.0)) == []
        assert app.handle_event(Event("CONVERSATION_ENDED", 1.0)) == []

    def test_meeting_start_end(self):
        app = RobotApplication()
        assert app.handle_event(Event("MEETING_STARTED", 0.0)) == []
        assert app.handle_event(Event("MEETING_ENDED", 1.0)) == []

    def test_custom_timeout(self):
        app = RobotApplication(absence_timeout_s=5.0)
        app.handle_event(Event("PERSON_ENTERED", 0.0))
        app.handle_event(Event("PERSON_LEFT", 1.0))
        assert app.handle_event(Event("TICK", 5.9)) == []
        assert app.handle_event(Event("TICK", 6.0)) == [
            make_effect("SPEECH", "再见", "farewell")
        ]

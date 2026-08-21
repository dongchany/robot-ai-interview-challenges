机器人迎宾应用 — 演示入口。


from robot_application import RobotApplication, Event


def run_demo_scenario():
    """运行需求中必须满足的 11 步场景。"""
    app = RobotApplication(absence_timeout_s=10.0)

    events = [
        Event("PERSON_ENTERED", 0),       # 挥手 + 欢迎光临
        Event("PERSON_ENTERED", 1),       # 无（同次在场不重复迎宾）
        Event("CONVERSATION_STARTED", 2), # 无
        Event("PERSON_ENTERED", 3),       # 无（对话期间抑制）
        Event("CONVERSATION_ENDED", 4),   # 无（结束后不补发）
        Event("PERSON_LEFT", 5),           # 无（送客由 TICK 触发）
        Event("TICK", 14),                 # 无（离开仅 9 秒）
        Event("TICK", 15),                 # 送客一次（离开满 10 秒）
        Event("TICK", 16),                 # 无（同次离场只送客一次）
        Event("PERSON_ENTERED", 20),       # 挥手 + 欢迎光临（新接待）
    ]

    print("=" * 60)
    print("  机器人迎宾应用 — 11 步必须场景演示")
    print("=" * 60)

    for event in events:
        effects = app.handle_event(event)
        if effects:
            for e in effects:
                print(f"  t={event.timestamp:>4}  {event.event_type:<22} -> [{e.effect_type}] {e.value}")
        else:
            print(f"  t={event.timestamp:>4}  {event.event_type:<22} -> (无输出)")

    print("=" * 60)
    print("  最终状态快照:")
    for key, value in app.snapshot().items():
        print(f"    {key}: {value}")
    print("=" * 60)


if __name__ == "__main__":
    run_demo_scenario()

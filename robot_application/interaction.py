# -*- coding: utf-8 -*-
"""对话 / 会议抑制窗口（InteractionGate）。

谁拥有什么：
- 本模块拥有"当前是否处于对话或会议期间"这一状态（嵌套计数）。
- 对话与会议可以重叠/嵌套（如会议中进行对话），START +1 / END -1，
  计数 > 0 即视为抑制窗口内。
- 抑制窗口内：不输出迎宾、送客、机器人动作；窗口结束后也不补发。
"""


class InteractionGate:
    def __init__(self) -> None:
        self._depth = 0

    @property
    def suppressed(self) -> bool:
        return self._depth > 0

    @property
    def depth(self) -> int:
        return self._depth

    def open(self) -> None:
        """CONVERSATION_STARTED / MEETING_STARTED。"""
        self._depth += 1

    def close(self) -> None:
        """CONVERSATION_ENDED / MEETING_ENDED。

        容忍未配对的 END（不会出现负数），避免一条乱序 END 永久卡死抑制。
        """
        if self._depth > 0:
            self._depth -= 1

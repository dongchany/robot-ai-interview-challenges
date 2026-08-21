from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ReceptionState:
    greeted: bool = False
    farewelled: bool = False

    def snapshot(self) -> ReceptionState:
        return replace(self)


class ReceptionTracker:
    """Owns greeting and farewell deduplication for the current visit cycle."""

    def __init__(self) -> None:
        self._state = ReceptionState()

    @property
    def greeted(self) -> bool:
        return self._state.greeted

    @property
    def farewelled(self) -> bool:
        return self._state.farewelled

    def mark_greeted(self) -> None:
        self._state = replace(self._state, greeted=True)

    def mark_farewelled(self) -> None:
        self._state = ReceptionState(greeted=False, farewelled=True)

    def reset_for_new_visit(self) -> None:
        self._state = ReceptionState()

    def snapshot(self) -> ReceptionState:
        return self._state.snapshot()

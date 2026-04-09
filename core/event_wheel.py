from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import itertools
from typing import List


@dataclass(order=True)
class TransitTicket:
    ready_cycle: int
    sequence: int
    open_cycle: int = field(compare=False)
    source: str = field(compare=False)
    target: str = field(compare=False)
    address: int = field(compare=False)
    value: int = field(compare=False)
    dirty: bool = field(compare=False)
    reason: str = field(compare=False)


class EventWheel:
    """Priority-queue event dispatcher keyed by target cycle."""

    def __init__(self) -> None:
        self.cycle = 0
        self._heap: List[TransitTicket] = []
        self._ids = itertools.count(1)

    def schedule(
        self,
        *,
        delay: int,
        source: str,
        target: str,
        address: int,
        value: int,
        dirty: bool,
        reason: str,
    ) -> None:
        ticket = TransitTicket(
            ready_cycle=self.cycle + delay,
            sequence=next(self._ids),
            open_cycle=self.cycle,
            source=source,
            target=target,
            address=address,
            value=value,
            dirty=dirty,
            reason=reason,
        )
        heapq.heappush(self._heap, ticket)

    def advance_one_cycle(self) -> List[TransitTicket]:
        self.cycle += 1
        completed: List[TransitTicket] = []

        while self._heap and self._heap[0].ready_cycle <= self.cycle:
            completed.append(heapq.heappop(self._heap))

        return completed

    def pending(self) -> bool:
        return bool(self._heap)

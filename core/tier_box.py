from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Tuple


MAX_32_BIT = 0xFFFFFFFF


@dataclass
class WordRecord:
    value: int
    dirty: bool
    last_touch: int


def validate_word(value: int) -> None:
    if value < 0 or value > MAX_32_BIT:
        raise ValueError("Instruction must be an unsigned 32-bit integer")


class TierBox:
    """One tier in the hierarchy with optional cache statistics and LRU eviction."""

    def __init__(
        self,
        label: str,
        capacity: int,
        latency: int,
        cache_stats: bool,
    ) -> None:
        self.label = label
        self.capacity = capacity
        self.latency = latency
        self.cache_stats = cache_stats

        self._lines: Dict[int, WordRecord] = {}

        self.hit_count = 0
        self.miss_count = 0
        self.eviction_count = 0

    def contains(self, address: int) -> bool:
        return address in self._lines

    def inspect(self, address: int, cycle: int) -> Optional[WordRecord]:
        line = self._lines.get(address)
        if self.cache_stats:
            if line is None:
                self.miss_count += 1
            else:
                self.hit_count += 1

        if line is None:
            return None

        line.last_touch = cycle
        return WordRecord(line.value, line.dirty, line.last_touch)

    def install(
        self,
        address: int,
        record: WordRecord,
        cycle: int,
        *,
        force_dirty: Optional[bool] = None,
    ) -> Optional[Tuple[int, WordRecord]]:
        validate_word(record.value)

        evicted: Optional[Tuple[int, WordRecord]] = None
        if address not in self._lines and len(self._lines) >= self.capacity:
            evicted_addr = min(
                self._lines,
                key=lambda key: self._lines[key].last_touch,
            )
            evicted_line = self._lines.pop(evicted_addr)
            self.eviction_count += 1
            evicted = (evicted_addr, WordRecord(evicted_line.value, evicted_line.dirty, evicted_line.last_touch))

        dirty_flag = record.dirty if force_dirty is None else force_dirty
        self._lines[address] = WordRecord(record.value, dirty_flag, cycle)
        return evicted

    def seed(self, address: int, value: int) -> None:
        validate_word(value)
        if len(self._lines) >= self.capacity:
            raise ValueError(f"Cannot seed {self.label}: capacity exceeded")
        self._lines[address] = WordRecord(value, False, 0)

    def overwrite(self, address: int, value: int, cycle: int, dirty: bool) -> None:
        validate_word(value)
        if address not in self._lines:
            raise ValueError(f"Address {address} not present in {self.label}")
        self._lines[address] = WordRecord(value, dirty, cycle)

    def mark_clean(self, address: int, cycle: int) -> None:
        if address not in self._lines:
            return
        line = self._lines[address]
        self._lines[address] = WordRecord(line.value, False, cycle)

    def dump_lines(self) -> Dict[int, WordRecord]:
        return {
            address: WordRecord(line.value, line.dirty, line.last_touch)
            for address, line in self._lines.items()
        }

    def iter_lines(self) -> Iterable[Tuple[int, WordRecord]]:
        for address, line in self._lines.items():
            yield address, WordRecord(line.value, line.dirty, line.last_touch)

    def __len__(self) -> int:
        return len(self._lines)

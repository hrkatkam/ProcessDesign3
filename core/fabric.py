from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from .event_wheel import EventWheel, TransitTicket
from .profile_loader import DesignProfile
from .tier_box import TierBox, WordRecord, validate_word


class HierarchyFabric:
    """Independent memory hierarchy simulator with strict adjacency routing."""

    ORDER = ["SSD", "DRAM", "L3", "L2", "L1"]
    LOOKUP = ["L1", "L2", "L3", "DRAM", "SSD"]

    def __init__(self, profile: DesignProfile) -> None:
        profile.validate()
        self.profile = profile

        self.tiers: Dict[str, TierBox] = {
            "SSD": TierBox("SSD", profile.ssd.capacity, profile.ssd.latency, False),
            "DRAM": TierBox("DRAM", profile.dram.capacity, profile.dram.latency, False),
            "L3": TierBox("L3", profile.l3.capacity, profile.l3.latency, True),
            "L2": TierBox("L2", profile.l2.capacity, profile.l2.latency, True),
            "L1": TierBox("L1", profile.l1.capacity, profile.l1.latency, True),
        }

        self.up = {
            "SSD": "DRAM",
            "DRAM": "L3",
            "L3": "L2",
            "L2": "L1",
        }
        self.down = {
            "L1": "L2",
            "L2": "L3",
            "L3": "DRAM",
            "DRAM": "SSD",
        }
        self.allowed_links = {
            ("SSD", "DRAM"),
            ("DRAM", "SSD"),
            ("DRAM", "L3"),
            ("L3", "DRAM"),
            ("L3", "L2"),
            ("L2", "L3"),
            ("L2", "L1"),
            ("L1", "L2"),
        }

        self.clock = EventWheel()
        self.access_trace: List[Dict[str, object]] = []
        self.movement_trace: List[Dict[str, object]] = []

    @property
    def cycle(self) -> int:
        return self.clock.cycle

    def preload_ssd(self, image: Iterable[Tuple[int, int]]) -> None:
        ssd = self.tiers["SSD"]
        for address, value in image:
            ssd.seed(address, value)

    def _guard_link(self, source: str, target: str) -> None:
        if (source, target) not in self.allowed_links:
            raise ValueError(
                f"Illegal transfer {source} -> {target}. Intermediate levels cannot be bypassed."
            )

    def _queue_transfer(
        self,
        *,
        source: str,
        target: str,
        address: int,
        record: WordRecord,
        reason: str,
    ) -> None:
        self._guard_link(source, target)
        delay = self.tiers[source].latency
        self.clock.schedule(
            delay=delay,
            source=source,
            target=target,
            address=address,
            value=record.value,
            dirty=record.dirty,
            reason=reason,
        )

    def _run_until_idle(self) -> None:
        while self.clock.pending():
            completed = self.clock.advance_one_cycle()
            for ticket in completed:
                self._apply_transfer(ticket)

    def _apply_transfer(self, ticket: TransitTicket) -> None:
        destination = self.tiers[ticket.target]
        incoming = WordRecord(ticket.value, ticket.dirty, self.cycle)
        evicted = destination.install(
            ticket.address,
            incoming,
            self.cycle,
            force_dirty=ticket.dirty,
        )

        self.movement_trace.append(
            {
                "opened": ticket.open_cycle,
                "closed": self.cycle,
                "source": ticket.source,
                "target": ticket.target,
                "address": ticket.address,
                "value": ticket.value,
                "dirty": ticket.dirty,
                "reason": ticket.reason,
            }
        )

        if evicted is None:
            return

        evicted_addr, evicted_record = evicted
        lower = self.down.get(ticket.target)
        if lower is None:
            return

        if destination.cache_stats:
            if evicted_record.dirty:
                self._queue_transfer(
                    source=ticket.target,
                    target=lower,
                    address=evicted_addr,
                    record=WordRecord(evicted_record.value, True, self.cycle),
                    reason=f"dirty LRU eviction from {ticket.target}",
                )
        else:
            self._queue_transfer(
                source=ticket.target,
                target=lower,
                address=evicted_addr,
                record=WordRecord(evicted_record.value, False, self.cycle),
                reason=f"storage spill from {ticket.target}",
            )

    def _find_line(self, address: int) -> Tuple[Optional[str], Optional[WordRecord]]:
        for tier_name in self.LOOKUP:
            line = self.tiers[tier_name].inspect(address, self.cycle)
            if line is not None:
                return tier_name, line
        return None, None

    def _promote_to_l1(self, source_tier: str, address: int, line: WordRecord) -> None:
        current_tier = source_tier
        promoted = WordRecord(line.value, False, self.cycle)

        while current_tier != "L1":
            upper_tier = self.up[current_tier]
            self._queue_transfer(
                source=current_tier,
                target=upper_tier,
                address=address,
                record=promoted,
                reason="read-fill",
            )
            self._run_until_idle()
            current_tier = upper_tier

    def fetch_instruction(self, address: int) -> Optional[int]:
        request_cycle = self.cycle
        source, line = self._find_line(address)

        if source is None or line is None:
            self.access_trace.append(
                {
                    "operation": "READ",
                    "address": address,
                    "request_cycle": request_cycle,
                    "done_cycle": self.cycle,
                    "result": "MISS",
                    "source": "NONE",
                    "value": None,
                }
            )
            return None

        if source != "L1":
            self._promote_to_l1(source, address, line)

        l1_line = self.tiers["L1"].inspect(address, self.cycle)
        resolved = l1_line.value if l1_line is not None else line.value

        self.access_trace.append(
            {
                "operation": "READ",
                "address": address,
                "request_cycle": request_cycle,
                "done_cycle": self.cycle,
                "result": "HIT" if source == "L1" else "MISS_RESOLVED",
                "source": source,
                "value": resolved,
            }
        )
        return resolved

    def write_instruction(self, address: int, value: int) -> None:
        validate_word(value)
        request_cycle = self.cycle

        source, line = self._find_line(address)
        if source is not None and line is not None and source != "L1":
            self._promote_to_l1(source, address, line)

        l1 = self.tiers["L1"]
        if l1.contains(address):
            l1.overwrite(address, value, self.cycle, True)
        else:
            evicted = l1.install(
                address,
                WordRecord(value, True, self.cycle),
                self.cycle,
                force_dirty=True,
            )
            if evicted is not None:
                evicted_addr, evicted_record = evicted
                if evicted_record.dirty:
                    self._queue_transfer(
                        source="L1",
                        target="L2",
                        address=evicted_addr,
                        record=WordRecord(evicted_record.value, True, self.cycle),
                        reason="dirty LRU eviction from L1",
                    )

        self._run_until_idle()

        self.access_trace.append(
            {
                "operation": "WRITE",
                "address": address,
                "request_cycle": request_cycle,
                "done_cycle": self.cycle,
                "result": "UPDATED_L1" if source is not None else "WRITE_ALLOCATE",
                "source": source or "CPU",
                "value": value,
            }
        )

    def flush_dirty_lines(self) -> None:
        for tier_name in ["L1", "L2", "L3", "DRAM"]:
            lower = self.down.get(tier_name)
            if lower is None:
                continue
            tier = self.tiers[tier_name]

            for address, line in list(tier.iter_lines()):
                if not line.dirty:
                    continue
                self._queue_transfer(
                    source=tier_name,
                    target=lower,
                    address=address,
                    record=WordRecord(line.value, True, self.cycle),
                    reason="final flush",
                )
                tier.mark_clean(address, self.cycle)

        self._run_until_idle()

    def verify_no_bypass(self) -> bool:
        for movement in self.movement_trace:
            pair = (str(movement["source"]), str(movement["target"]))
            if pair not in self.allowed_links:
                return False
        return True

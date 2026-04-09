from __future__ import annotations

from .fabric import HierarchyFabric


class ConsoleRender:
    """Pretty printer for assignment-required output sections."""

    def __init__(self, fabric: HierarchyFabric) -> None:
        self.fabric = fabric

    def emit_configuration(self) -> None:
        print("\n" + "-" * 76)
        print("HIERARCHY CONFIGURATION")
        print("-" * 76)
        for name in ["SSD", "DRAM", "L3", "L2", "L1"]:
            tier = self.fabric.tiers[name]
            print(
                f"{name:<4} capacity={tier.capacity:>4} instructions | latency={tier.latency:>2} cycles"
            )
        print("Rule check: SSD > DRAM > L3 > L2 > L1")
        print("Transfer policy: adjacent-only (no bypass)")

    def emit_access_trace(self) -> None:
        print("\n" + "-" * 76)
        print("INSTRUCTION ACCESS TRACE")
        print("-" * 76)
        for idx, row in enumerate(self.fabric.access_trace, start=1):
            value_str = "None" if row["value"] is None else f"0x{int(row['value']):08X}"
            print(
                f"{idx:>3}. op={row['operation']:<5} addr={int(row['address']):>4} "
                f"req={int(row['request_cycle']):>4} done={int(row['done_cycle']):>4} "
                f"result={row['result']:<13} source={row['source']:<5} value={value_str}"
            )

    def emit_movement_trace(self) -> None:
        print("\n" + "-" * 76)
        print("DATA MOVEMENT TRACE")
        print("-" * 76)
        for idx, row in enumerate(self.fabric.movement_trace, start=1):
            print(
                f"{idx:>3}. t{int(row['opened']):>4}->t{int(row['closed']):>4} "
                f"{row['source']:<4}->{row['target']:<4} addr={int(row['address']):>4} "
                f"value=0x{int(row['value']):08X} dirty={str(row['dirty']):<5} "
                f"reason={row['reason']}"
            )

    def emit_cache_stats(self) -> None:
        print("\n" + "-" * 76)
        print("CACHE HIT/MISS + LRU EVICTION SUMMARY")
        print("-" * 76)
        for name in ["L1", "L2", "L3"]:
            tier = self.fabric.tiers[name]
            total = tier.hit_count + tier.miss_count
            hit_rate = (tier.hit_count / total * 100.0) if total else 0.0
            print(
                f"{name:<2} hits={tier.hit_count:>4} misses={tier.miss_count:>4} "
                f"evictions={tier.eviction_count:>4} hit_rate={hit_rate:>6.2f}%"
            )

    def emit_final_state(self) -> None:
        print("\n" + "-" * 76)
        print("FINAL STATE OF EACH MEMORY LEVEL")
        print("-" * 76)
        for name in ["SSD", "DRAM", "L3", "L2", "L1"]:
            tier = self.fabric.tiers[name]
            print(f"\n{name} ({len(tier)}/{tier.capacity}):")
            lines = list(tier.iter_lines())
            if not lines:
                print("  (empty)")
                continue
            for address, line in lines[:20]:
                dirty_mark = " *dirty" if line.dirty else ""
                print(f"  addr={address:>4} value=0x{line.value:08X}{dirty_mark}")
            if len(lines) > 20:
                print(f"  ... {len(lines) - 20} additional lines")

    def emit_summary(self) -> None:
        print("\n" + "-" * 76)
        print("SUMMARY")
        print("-" * 76)
        print(f"Total operations: {len(self.fabric.access_trace)}")
        print(f"Final cycle: {self.fabric.cycle}")
        print(f"Total transfers: {len(self.fabric.movement_trace)}")
        print(f"No-bypass verification: {self.fabric.verify_no_bypass()}")
        print("Hierarchy path enforced: SSD -> DRAM -> L3 -> L2 -> L1 -> CPU")

    def emit_all(self) -> None:
        self.emit_configuration()
        self.emit_access_trace()
        self.emit_movement_trace()
        self.emit_cache_stats()
        self.emit_final_state()
        self.emit_summary()

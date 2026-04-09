from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class TierSpec:
    capacity: int
    latency: int


@dataclass(frozen=True)
class DesignProfile:
    ssd: TierSpec
    dram: TierSpec
    l3: TierSpec
    l2: TierSpec
    l1: TierSpec

    def validate(self) -> None:
        capacities = [
            ("SSD", self.ssd.capacity),
            ("DRAM", self.dram.capacity),
            ("L3", self.l3.capacity),
            ("L2", self.l2.capacity),
            ("L1", self.l1.capacity),
        ]
        latencies = [
            ("SSD", self.ssd.latency),
            ("DRAM", self.dram.latency),
            ("L3", self.l3.latency),
            ("L2", self.l2.latency),
            ("L1", self.l1.latency),
        ]

        if not (
            self.ssd.capacity
            > self.dram.capacity
            > self.l3.capacity
            > self.l2.capacity
            > self.l1.capacity
            > 0
        ):
            raise ValueError("Capacity rule failed: SSD > DRAM > L3 > L2 > L1 > 0")

        for label, value in latencies:
            if value <= 0:
                raise ValueError(f"Latency must be > 0 for {label}")

        for label, value in capacities:
            if value <= 0:
                raise ValueError(f"Capacity must be > 0 for {label}")

    @classmethod
    def from_json(cls, json_path: str | Path) -> "DesignProfile":
        path = Path(json_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        profile = cls(
            ssd=TierSpec(**payload["ssd"]),
            dram=TierSpec(**payload["dram"]),
            l3=TierSpec(**payload["l3"]),
            l2=TierSpec(**payload["l2"]),
            l1=TierSpec(**payload["l1"]),
        )
        profile.validate()
        return profile

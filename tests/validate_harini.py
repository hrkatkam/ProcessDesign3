"""Validation checks for Harini submission correctness."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.fabric import HierarchyFabric
from core.profile_loader import DesignProfile
from core.scenario import build_operations, build_program_image


def run_checks() -> None:
    profile = DesignProfile.from_json(ROOT / "profile.json")
    fabric = HierarchyFabric(profile)
    fabric.preload_ssd(build_program_image(160))

    for op, address, value in build_operations()[:18]:
        if op == "READ":
            fabric.fetch_instruction(address)
        elif op == "WRITE":
            assert value is not None
            fabric.write_instruction(address, value)

    fabric.flush_dirty_lines()

    assert fabric.verify_no_bypass(), "Bypass violation detected"
    assert fabric.cycle > 0, "Clock did not advance"
    assert len(fabric.movement_trace) > 0, "No movement trace produced"

    for movement in fabric.movement_trace:
        src = movement["source"]
        dst = movement["target"]
        assert (src, dst) in fabric.allowed_links, f"Illegal hop found: {src}->{dst}"

    print("Harini validation checks passed")


if __name__ == "__main__":
    run_checks()

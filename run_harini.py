"""Independent entrypoint for the Harini memory hierarchy submission."""

from pathlib import Path

from core.fabric import HierarchyFabric
from core.profile_loader import DesignProfile
from core.render import ConsoleRender
from core.scenario import build_operations, build_program_image


def run() -> None:
    project_root = Path(__file__).resolve().parent
    profile_path = project_root / "profile.json"

    profile = DesignProfile.from_json(profile_path)
    fabric = HierarchyFabric(profile)

    fabric.preload_ssd(build_program_image())

    operations = build_operations()
    for op, address, value in operations:
        if op == "READ":
            fabric.fetch_instruction(address)
        elif op == "WRITE":
            assert value is not None
            fabric.write_instruction(address, value)

    fabric.flush_dirty_lines()

    renderer = ConsoleRender(fabric)
    print("\n" + "=" * 76)
    print("HARINI MEMORY HIERARCHY SIMULATION")
    print("Author: Rohaan Mohammed")
    print("=" * 76)
    print(f"Executing {len(operations)} CPU operations...")
    renderer.emit_all()


if __name__ == "__main__":
    run()

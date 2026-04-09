from __future__ import annotations

from typing import List, Optional, Tuple


Operation = Tuple[str, int, Optional[int]]


def build_program_image(count: int = 220) -> List[Tuple[int, int]]:
    """Create deterministic 32-bit instructions for SSD preload."""
    image: List[Tuple[int, int]] = []
    for index in range(count):
        address = index * 4
        value = ((index * 31) ^ 0x0F0F0F0F) & 0xFFFFFFFF
        image.append((address, value))
    return image


def build_operations() -> List[Operation]:
    """Read/write script intentionally triggering misses, LRU evictions, and write-backs."""
    ops: List[Operation] = []

    for address in range(0, 72, 4):
        ops.append(("READ", address, None))

    ops.extend(
        [
            ("READ", 0, None),
            ("READ", 4, None),
            ("WRITE", 8, 0xFACEB00C),
            ("WRITE", 116, 0xAA551234),
            ("READ", 8, None),
            ("READ", 116, None),
            ("READ", 76, None),
            ("READ", 80, None),
            ("READ", 84, None),
            ("WRITE", 88, 0x0BADF00D),
            ("READ", 88, None),
            ("READ", 92, None),
            ("READ", 96, None),
        ]
    )

    return ops

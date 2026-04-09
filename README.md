# Harini - Memory Hierarchy Simulation (Task 3)

Georgia State University  
CSC 4210/6210 Computer Architecture  
Processor Design Semester Project - Task 3

Author: Rohaan Mohammed

## Overview

This folder is a fully self-contained implementation of the assignment requirements.
It simulates instruction movement through a strict hierarchy:

SSD -> DRAM -> L3 -> L2 -> L1 -> CPU

This implementation uses a distinct event-wheel model and LRU cache eviction behavior.
All instruction values are validated as unsigned 32-bit integers.

## Requirement Coverage

### Section 1: Memory System Design
- SSD, DRAM, L3, L2, and L1 tiers are implemented.
- The data path is enforced as SSD -> DRAM -> L3 -> L2 -> L1 -> CPU.
- Non-adjacent transfers are rejected.

### Section 2: Parameterization
- Tier capacities and latencies are loaded from `profile.json`.
- Validation enforces SSD > DRAM > L3 > L2 > L1.

### Section 3: Data Movement and Clock
- Transfers are processed by an event-wheel scheduler.
- Each transfer consumes multiple cycles according to source-tier latency.

### Section 4: Read/Write Operations
- `fetch_instruction(address)` handles reads.
- `write_instruction(address, value)` handles writes.
- Dirty write-backs flow to lower levels when evictions/flushes occur.

### Section 5: Cache Behavior
- Cache-full conditions trigger eviction.
- Replacement policy: LRU (bonus feature implemented).

### Section 6: Data Movement Rules
- Transfers are allowed only between adjacent tiers.
- Movement trace can be audited to verify no bypasses.

## Program Output

Running this project prints:
1. Memory hierarchy configuration.
2. Instruction access trace.
3. Data movement trace across hierarchy levels.
4. Cache hit/miss + eviction summary.
5. Final state of each memory level.
6. Summary with no-bypass verification.

## File Structure

- `run_harini.py` - entrypoint.
- `profile.json` - capacities and latencies.
- `core/profile_loader.py` - profile parsing and validation.
- `core/tier_box.py` - tier storage, 32-bit validation, LRU bookkeeping.
- `core/event_wheel.py` - cycle scheduler.
- `core/fabric.py` - hierarchy simulation and movement rules.
- `core/scenario.py` - deterministic instruction image and operation script.
- `core/render.py` - output renderer.
- `tests/validate_harini.py` - basic correctness checks.

## How To Run

From the `Harini` folder:

```bash
python3 run_harini.py
```

Run validation checks:

```bash
python3 tests/validate_harini.py
```

## Final Prompt Answer

Can video recordings be uploaded to youtube? **Yes**

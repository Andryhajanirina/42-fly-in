# Fly-in challenge maps

This directory contains ten maps for testing parsing, route selection, capacity handling, restricted-zone transit, and multi-drone scheduling.

## Map categories

### Easy
- `01_linear_path.txt` — linear route (2 drones).
- `02_simple_fork.txt` — alternative branches (4 drones).
- `03_basic_capacity.txt` — zone and link capacity (4 drones).

### Medium
- `01_dead_end_trap.txt` — dead ends and route choice (5 drones).
- `02_circular_loop.txt` — circular alternatives and a restricted-zone bottleneck (6 drones).
- `03_priority_puzzle.txt` — route choice with priority zones (5 drones).

### Hard
- `01_maze_nightmare.txt` — maze topology with traps and loops (8 drones).
- `02_capacity_hell.txt` — tight zone and connection capacities (12 drones).
- `03_ultimate_challenge.txt` — combined routing and capacity constraints (15 drones).

### Challenger
- `01_the_impossible_dream.txt` — a large routing and capacity challenge (25 drones).

## Zone types and attributes

- `normal`: standard one-turn movement.
- `priority`: one-turn movement and a pathfinding preference when route costs tie.
- `restricted`: two-turn entry, with the drone in transit on the connection during the first turn.
- `blocked`: inaccessible.
- `max_drones`: overrides ordinary zone occupancy capacity.
- `max_link_capacity`: overrides connection capacity.

## Run the maps

From the repository root:

```bash
make -s run ARGS="maps/easy/01_linear_path.txt"
```

Run all supplied maps and count simulation turns:

```bash
for map in maps/{easy,medium,hard,challenger}/*.txt; do
    output=$(mktemp)
    if timeout 60s make -s run ARGS="$map" > "$output"; then
        printf "%s: %s turns\\n" "$map" "$(wc -l < "$output")"
    else
        printf "%s: FAILED\\n" "$map"
    fi
    rm -f "$output"
done
```

## Current benchmark

Turn counts measured locally with the current implementation:

| Map | Turns |
|---|---:|
| Easy / 01_linear_path | 4 |
| Easy / 02_simple_fork | 4 |
| Easy / 03_basic_capacity | 4 |
| Medium / 01_dead_end_trap | 8 |
| Medium / 02_circular_loop | 15 |
| Medium / 03_priority_puzzle | 7 |
| Hard / 01_maze_nightmare | 13 |
| Hard / 02_capacity_hell | 16 |
| Hard / 03_ultimate_challenge | 26 |
| Challenger / 01_the_impossible_dream | 43 |

Benchmarks depend on the code revision and execution environment; rerun the command above after changes. The optional Challenger performance target is fewer than 45 turns.

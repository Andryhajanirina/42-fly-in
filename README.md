# Fly-in

Fly-in is a Python application that simulates a fleet of drones travelling through a bidirectional network of zones. The objective is to deliver every drone from the start zone to the end zone in as few simulation turns as possible while respecting zone occupancy, connection capacity, and movement constraints.

The implementation uses object-oriented domain models and a graph built directly with Python dictionaries and sets. It does not rely on graph-logic libraries such as NetworkX or graphlib.

## Features

- Parse and validate map files, including zone types and capacity attributes.
- Represent zones, connections, and drones with typed domain models.
- Search for multiple simple candidate routes, accounting for restricted-zone movement costs and priority-zone preferences.
- Distribute drones across candidate routes using estimated route cost and resource queue delays.
- Schedule simultaneous movements while enforcing zone and connection capacities.
- Model restricted-zone crossings as two-turn movements with reservations.
- Detect stalled simulations and report invalid maps clearly.
- Keep the command-line movement log limited to drones that move during each turn.
- Offer an optional Pygame interface with animated drones and turn-by-turn controls.

## Requirements

- Python 3.10 or newer
- `venv` support

The project uses a local `.venv/` environment. Development dependencies (flake8 and mypy) are installed there; no graph library is required. Pygame is an optional dependency used only by the graphical interface.

## Installation

From the repository root:

```bash
make install
```

This creates `.venv/` when needed and installs the packages listed in `requirements.txt`.

## Run a map

The terminal interface remains the default and does not require Pygame. To install the optional graphical dependency:

```bash
make install-gui
```

Launch the animated interface with:

```bash
make run ARGS="--gui maps/easy/01_linear_path.txt"
```

The GUI displays the network, zone types, capacities, drone positions, and the current turn. Use Play/Pause, Step, and Reset, or the keyboard shortcuts Space, N, and R. Press Escape to close the window.

```bash
make run ARGS="maps/easy/01_linear_path.txt"
```

For clean output without Make's echoed command:

```bash
make -s run ARGS="maps/easy/01_linear_path.txt"
```

Each output line represents one simulation turn and contains only movements made during that turn. A normal move is displayed as `D1-zone_name`; entering a restricted zone is displayed as `D1-connection_name`, followed by the arrival movement on the next turn.

Run any supplied map by replacing the path with a file under `maps/easy/`, `maps/medium/`, `maps/hard/`, or `maps/challenger/`.

## Tests and code quality

Run the unit and integration tests:

```bash
python -m unittest discover -s tests -v
```

Run the standard and strict code-quality checks:

```bash
make lint
make lint-strict
```

All Makefile checks use the tools installed in `.venv/`. Activating the environment manually is optional:

```bash
source .venv/bin/activate
# ... run Python commands ...
deactivate
```

## Architecture

| File | Responsibility |
|---|---|
| `models.py` | Zone types, zones, connections, and drones |
| `graph.py` | Bidirectional adjacency-list graph |
| `map_parser.py` | Map parsing, attribute handling, and validation |
| `pathfinder.py` | Bounded enumeration of candidate simple routes |
| `simulation.py` | Fleet initialization and heuristic route distribution |
| `scheduler.py` | Capacity-aware simultaneous movement and restricted-zone reservations |
| `exceptions.py` | Map parsing and simulation exceptions |
| `main.py` | Command-line entry point |
| `visualizer.py` | Optional terminal formatting helpers |
| `pygame_visualizer.py` | Optional animated graphical interface |
| `tests/` | Unit and command-line integration tests |
| `maps/` | Supplied challenge maps |

## Movement and capacity rules

- Connections are bidirectional.
- Blocked zones cannot be entered.
- Normal and priority zones take one turn to enter.
- Restricted zones take two turns: the drone first enters transit on the connection and arrives in the restricted zone on the following turn.
- A drone cannot wait in transit.
- Normal zone capacity defaults to one and can be changed with `max_drones`.
- Connection capacity defaults to one and can be changed with `max_link_capacity`.
- Start and end zones have unlimited occupancy.
- A drone leaving a zone frees its occupancy slot during the same turn.
- Priority zones have the same movement cost as normal zones but are preferred when candidate route costs tie.

## Route selection and scheduling

The pathfinder enumerates a bounded number of distinct simple routes in movement-cost order. It excludes blocked zones and uses priority-zone presence as a tie-break preference.

The simulation assigns routes greedily. For each drone, it chooses the candidate route with the lowest movement cost plus an estimate of the largest queue delay on the route's intermediate zones and links. This is a heuristic, not a proof of globally optimal routing.

The scheduler then resolves actual movements turn by turn, checking active link usage, zone occupancy, and reservations for restricted-zone transit. Drones are delivered when they reach the end zone.

## Current benchmark

The following turn counts were measured locally on the supplied maps using `make -s run`:

| Category | Map | Turns |
|---|---|---:|
| Easy | `01_linear_path` | 4 |
| Easy | `02_simple_fork` | 4 |
| Easy | `03_basic_capacity` | 4 |
| Medium | `01_dead_end_trap` | 8 |
| Medium | `02_circular_loop` | 15 |
| Medium | `03_priority_puzzle` | 7 |
| Hard | `01_maze_nightmare` | 13 |
| Hard | `02_capacity_hell` | 16 |
| Hard | `03_ultimate_challenge` | 26 |
| Challenger | `01_the_impossible_dream` | 43 |

These are observed results for the current implementation and supplied maps, not guarantees for arbitrary maps or environments. The optional Challenger target is fewer than 45 turns.

## Use of AI

AI assistance was used to discuss the subject, plan and review the architecture, identify edge cases, and support implementation and documentation. The project author is responsible for reviewing, understanding, testing, and validating the submitted code.

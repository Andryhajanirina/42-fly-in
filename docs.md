# Fly-in — Project architecture

## Objective

Deliver every drone from one start zone to one end zone in as few discrete simulation turns as possible. The implementation must respect zone occupancy, connection capacity, movement costs, and simultaneous movement rules.

## Repository structure

- **main.py** — command-line entry point and application orchestration.
- **models.py** — domain types: `ZoneType`, `Zone`, `Connection`, and `Drone`.
- **graph.py** — `ZoneGraph`, a bidirectional adjacency-list graph built with dictionaries and sets.
- **map_parser.py** — reads and validates map syntax, metadata, and connection declarations.
- **pathfinder.py** — enumerates bounded candidate simple paths, excluding blocked zones and accounting for movement costs and priority preference.
- **simulation.py** — initializes the fleet and greedily distributes drones across candidate routes using estimated resource queue delays.
- **scheduler.py** — schedules simultaneous moves while checking zone and link capacities and restricted-zone reservations.
- **exceptions.py** — line-aware map parsing errors and simulation errors.
- **visualizer.py** — optional formatting helpers; it does not alter simulation state.
- **tests/** — unit tests and command-line integration tests.
- **maps/** — supplied easy, medium, hard, and challenger maps.

No graph-logic library is used.

## Execution flow

1. The CLI receives a map-file path.
2. The parser validates the file and builds a graph.
3. The pathfinder enumerates up to the requested number of candidate simple routes in movement-cost order.
4. The simulation assigns a route to each drone. The score combines route movement cost with an estimate of the largest queue delay on intermediate zones and links.
5. The scheduler advances restricted-zone transits, identifies candidate moves, and checks link capacity, zone occupancy, and reservations.
6. The simulation repeats until every drone reaches the end zone or the scheduler cannot make progress.
7. The CLI prints one line per turn, containing only movements made during that turn.

## Core domain rules

### Zone types

- **normal** — one turn to enter.
- **priority** — one turn to enter; preferred by the pathfinder when route movement costs tie.
- **restricted** — two turns to enter. The drone first moves into transit on the connection and arrives in the zone on the following turn. It cannot wait in transit.
- **blocked** — cannot be entered.

### Capacity

- Normal zone capacity defaults to one. The `max_drones` attribute overrides this value.
- Connection capacity defaults to one. The `max_link_capacity` attribute overrides this value.
- Start and end zones have unlimited occupancy.
- A drone leaving a zone frees capacity during the same turn.
- A restricted-zone transit reserves a slot in its destination until arrival.

### Map validation

The parser validates positive drone counts and capacity attributes, unique zone names, one start and one end declaration, supported zone types and attributes, and connections between zones already declared. Connections are bidirectional and duplicate edges are rejected, including reversed duplicates.

## Route search and allocation

`PathFinder.find_routes` returns up to `max_routes` distinct simple paths. It uses uniform-cost enumeration, so paths are emitted in movement-cost order; priority-zone presence breaks equal-cost ties. Blocked zones are excluded. Search is bounded by an expansion limit to avoid unbounded work on highly connected graphs.

`DroneSimulation._distribute_routes` assigns routes greedily in drone-ID order. It estimates workload on intermediate zones and links and adds the largest estimated resource queue delay to route movement cost. This heuristic improves distribution across alternatives on the supplied challenge maps, but it is not an exact global optimizer.

## Turn scheduling

For each turn, the scheduler:
1. Completes restricted-zone transits that have reached their arrival turn.
2. Builds movement candidates for drones that are not delivered or in transit.
3. Tracks active link usage and projected zone occupancy.
4. Accepts movements while respecting link capacity, zone capacity, and restricted-zone reservations.
5. Applies accepted movements and marks drones delivered when they reach the end zone.

Departures reduce projected occupancy before accepted movements are applied, allowing a zone's capacity to be reused during the same turn. Deferred candidates are retried while accepted movements continue to free resources.

If no movement can be made while drones remain undelivered, the simulation raises a `SimulationError` rather than looping forever.

## Development environment and commands

The project targets Python 3.10+ and uses a local `.venv/` environment.

```bash
make install
make run ARGS="maps/easy/01_linear_path.txt"
make -s run ARGS="maps/easy/01_linear_path.txt"
python -m unittest discover -s tests -v
make lint
make lint-strict
make clean
```

The development dependencies are flake8 and mypy. The Makefile invokes the local environment's tools directly, so manual activation is optional.

## Current supplied-map benchmark

Measured turn counts from the current implementation:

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

These figures are benchmark observations, not guaranteed upper bounds.

## Design and peer-review notes

**Why use an adjacency list?**  
It stores only existing edges and provides direct access to a zone's neighbors, which is suitable for sparse maps.

**Why not use NetworkX or graphlib?**  
The subject forbids graph-logic libraries. The graph is implemented directly with dictionaries and sets.

**Why distinguish blocked and restricted zones?**  
Blocked zones are inaccessible. Restricted zones are accessible but require a two-turn crossing.

**What do the capacity attributes control?**  
`max_drones` limits ordinary zone occupancy; `max_link_capacity` limits simultaneous use of a connection. Start and end occupancy is unlimited.

**Can a drone wait in transit?**  
No. Restricted-zone transit completes on the following turn.

**How are same-turn departures handled?**  
The scheduler updates projected occupancy as moves are accepted, so departures can free slots for arrivals during that turn.

**Does route allocation guarantee the globally fastest schedule?**  
No. Candidate enumeration and route allocation use bounded search and a greedy heuristic. The scheduler enforces movement constraints, while the heuristic aims to reduce congestion.

**How are deadlocks handled?**  
The simulation detects a turn with no movements while drones remain undelivered and raises a clear error.

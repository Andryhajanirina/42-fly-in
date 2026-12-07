# Fly-in — Project architecture

## Objective

Route all drones from one start zone to one end zone in as few discrete turns as possible. The implementation must respect zone occupancy, connection capacity, movement costs, and simultaneous movement rules.

## File map

- **main.py** — command-line entry point and application orchestration.
- **models.py** — domain types: `ZoneType`, `Zone`, `Connection`, and `Drone`.
- **graph.py** — `ZoneGraph`, a bidirectional adjacency-list graph built with dictionaries and sets. No graph library is used.
- **map_parser.py** — reads and validates map syntax, metadata, and connection declarations.
- **pathfinder.py** — searches candidate paths, excluding blocked zones and accounting for movement costs and priority preference.
- **scheduler.py** — selects simultaneous moves while checking zone and link capacity.
- **simulation.py** — owns the fleet and advances the simulation turn by turn.
- **visualizer.py** — renders optional terminal feedback separately from the required movement log.
- **exceptions.py** — line-aware map parsing errors and simulation errors.
- **Makefile** — creates the virtual environment and provides install, run, debug, clean, lint, and lint-strict commands.
- **requirements.txt** — development dependencies (flake8 and mypy), installed inside `.venv/`.
- **.gitignore** — excludes the virtual environment, caches, and generated files.
- **README.md** — English project overview and usage documentation.

## Python virtual environment

The project uses a local virtual environment named `.venv` so its development dependencies remain isolated from the system Python and other projects.

From the repository root, run:

```bash
make install
```

This command:
1. Creates `.venv/` with `python3 -m venv` if it does not already exist.
2. Upgrades pip inside that environment.
3. Installs the packages listed in `requirements.txt` into that environment.

The other Makefile commands call `.venv/bin/python`, `.venv/bin/flake8`, and `.venv/bin/mypy` directly. Activating the environment manually is optional:

```bash
source .venv/bin/activate
deactivate
```

The `.venv/` directory is ignored by Git and must not be committed. To recreate the environment from scratch, run `make clean` followed by `make install`.

## Planned execution flow

1. The CLI receives a map-file path.
2. The parser validates the file and builds a graph.
3. The pathfinder computes candidate routes.
4. The scheduler assigns valid movements for each turn.
5. The simulation updates positions and transit states until all drones arrive.
6. The visualizer displays optional colored feedback; the movement log follows the subject's exact format.

The map parser, weighted pathfinder, capacity-aware scheduler, simulation engine, and command-line orchestration are implemented. The current simulation gives every drone the same shortest route; multi-route allocation and performance optimization remain open.

## Core rules to preserve

- Exactly one start and one end zone.
- Zone names are unique and contain neither spaces nor dashes.
- Connections are bidirectional, connect already-defined zones, and cannot be duplicated (including reversed endpoints).
- Zone types are normal, blocked, restricted, and priority.
- Blocked zones cannot be entered.
- Entering a restricted zone costs two turns. A drone is in transit on the connection and must arrive on the following turn; it cannot wait in transit.
- Normal and priority entries cost one turn; priority is a pathfinding preference.
- Normal zones default to capacity one. `max_drones` changes this, except start and end zones have unlimited capacity.
- Connections default to capacity one; `max_link_capacity` changes this.
- Drones leaving a zone free capacity during the same turn.
- Each output line represents one turn; drones that do not move are omitted.

## Development plan

1. Finish the parser and line-specific validation errors.
2. Implement graph traversal and weighted route search.
3. Model reservations for zone and connection capacity.
4. Improve route allocation so drones can use alternative paths when that reduces congestion.
5. Refine waiting and scheduling strategies, then benchmark the supplied easy, medium, and hard maps.
6. Add optional colored terminal feedback without changing the required movement log.
7. Expand edge-case and end-to-end tests as the scheduling strategy evolves.

Subject performance targets: easy maps under 10 turns, medium maps in 10–30 turns, and hard maps under 60 turns. The optional Challenger target is to beat 45 turns.

## Simulated peer-evaluation questions

**1. Why not use NetworkX or graphlib?**  
The subject explicitly forbids libraries that provide graph logic. The graph is represented directly with Python dictionaries and sets.

**2. Why an adjacency list?**  
It stores only existing edges and provides direct access to a zone's neighbors, which is suitable for sparse maps.

**3. What is the difference between blocked and restricted zones?**  
A blocked zone cannot be entered. Entering a restricted zone is allowed but takes two turns.

**4. What does `max_drones` control?**  
The maximum number of drones that can occupy an ordinary zone simultaneously. Start and end zones are exempt.

**5. What does `max_link_capacity` control?**  
The maximum number of drones that may traverse a connection simultaneously.

**6. Can a drone wait while in transit to a restricted zone?**  
No. It must reach its destination after the required two-turn movement and cannot wait on the connection.

**7. How do simultaneous departures affect capacity?**  
Drones leaving a zone free capacity during that same turn. Incoming moves are checked against the resulting occupancy.

**8. What does priority mean?**  
A priority zone still costs one turn to enter, like a normal zone, but should be preferred during pathfinding.

**9. Why separate the visualizer from the simulator?**  
The simulator should decide and record valid movements. The visualizer should only present that state and must not alter simulation logic.

**10. What should happen on invalid input?**  
Parsing must stop and report the line number and cause clearly.

**11. Why detect deadlocks?**  
To prevent an endless simulation when no valid movement can make progress.

**12. How will performance be evaluated?**  
By the total number of turns needed to deliver every drone, with code quality and secondary metrics considered when turn counts tie.

These answers describe the subject and the intended architecture. Revise them if implementation choices evolve.

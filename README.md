*This project has been created as part of the 42 curriculum by <your-42-login>.*

# Fly-in

## Description

Fly-in is a Python application that routes a fleet of drones through a network of connected zones. Its goal is to deliver every drone from a unique start zone to a unique end zone in the fewest simulation turns while respecting zone occupancy, connection capacity, and movement constraints.

The application is designed with object-oriented components: domain models, a graph representation, a map parser, pathfinding, a turn scheduler, a simulation engine, and a terminal visualizer.

> **Status:** The map parser, weighted pathfinder, capacity-aware scheduler, simulation engine, and command-line entry point are implemented. Multi-route optimization and challenge-map performance tuning remain in progress.

## Instructions

Python 3.10+ and `venv` support are required.

### Create the virtual environment and install dependencies

```bash
make install
```

This creates the local `.venv/` directory and installs the development dependencies inside it. No global Python packages are installed.

### Run the project

```bash
make run ARGS="path/to/map_file"
```

### Code quality checks

```bash
make lint
make lint-strict
```

### Debug and cleanup

```bash
make debug ARGS="path/to/map_file"
make clean
```

All Makefile commands use the Python interpreter and tools from `.venv/`. You do not need to activate the environment manually.

If you prefer to activate it in your shell:

```bash
source .venv/bin/activate
```

Then you can run Python commands directly. Use `deactivate` to leave the environment.

## Algorithm and implementation strategy

The graph will be implemented with Python dictionaries and sets; graph-logic libraries such as NetworkX and graphlib are forbidden. The planned pipeline parses and validates a map, builds the graph, searches candidate routes using zone costs and priority preferences, schedules simultaneous moves against zone/link capacities, then runs and displays the simulation.

Correctness comes first: blocked zones cannot be entered; restricted-zone movements take two turns and cannot wait in transit; start/end occupancy is unlimited; ordinary zone and connection capacities must be respected. The current simulation assigns the same shortest route to every drone; route diversification and performance optimization remain future work.

## Visual representation

The planned terminal visualizer will use optional ANSI colors to display zones and movements. Presentation will remain separate from the required simulation movement log.

## Example input and expected output

Run a supplied map with `make run ARGS="maps/easy/01_linear_path.txt"`. Each output line represents one turn and lists only movements, for example `D1-zone_name` or `D1-connection_name` while travelling toward a restricted zone. Invalid maps and stalled simulations are reported on standard error.

## Resources

- Python documentation: https://docs.python.org/3/
- Python venv: https://docs.python.org/3/library/venv.html
- Python unittest: https://docs.python.org/3/library/unittest.html
- flake8: https://flake8.pycqa.org/
- mypy: https://mypy.readthedocs.io/

### Use of AI

AI assistance is used to discuss the subject, plan the architecture, identify edge cases, and prepare technical explanations. Suggestions and generated code must be reviewed, tested, and understood by the project author. This section will be updated to describe the actual use of AI during implementation.

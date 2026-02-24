# EvoArena: Python Game Theory Simulator (Console & GUI)

## Overview
EvoArena is a config-driven game theory simulator with both **console** and **graphical user interface (GUI)** modes. It supports single (human vs AI), multi (human vs human), and auto (AI vs AI) modes. Currently implements Prisoner's Dilemma (PD), Hawk-Dove, and Stag Hunt games, with easy extensibility for additional games and strategies via `config.json` and strategy registry.

## Quick Start

### Console Mode (Interactive)
Run the simulator in interactive console mode:
```bash
python main.py
```

### GUI Mode
Launch the graphical interface:
```bash
python main.py --gui
```

### Web Mode
Launch the web server GUI:
```bash
python main.py --web
```
Then open http://127.0.0.1:5000 in your browser.

### Batch Mode (Non-Interactive)
Run simulations from configuration files:
```bash
python main.py -f configs/single-match-PD.json
python main.py -f configs/evolution-hawkedove.json
```

## Web Mode Features
- Launches a Flask web server for running simulations from a browser
- Provides JSON API endpoints for configuration and simulation execution
- Includes a simple built-in HTML page for running simulations and submitting human move lists

## GUI Mode Features

The GUI provides an intuitive interface for running simulations:

### Configuration Panel
- **Game Selection**: Dropdown menu to choose between PD, Hawk-Dove, and Stag Hunt
- **Simulation Type**: Select from 4 simulation modes (Basic Game, Repeated Match, Tournament, Evolution)
- **Dynamic Parameters**: Parameter inputs change based on selected simulation type:
  - **Basic Game**: Mode selection (Auto/Human vs AI/Human vs Human), strategy selection, rounds
  - **Repeated Match**: Strategy selection, rounds, noise level
  - **Round-Robin Tournament**: Rounds per match, repeats, noise level
  - **Evolutionary Simulation**: Population size, generations, rounds per match, noise, plot display option

### Output & Results Panel
- Real-time display of simulation progress and results
- Scrollable text area showing detailed output from simulations
- Status bar indicating simulation state (Ready, Running, Complete, Error)
- Clear button to reset output between runs

### Control Buttons
- **Start Simulation**: Launches the selected simulation with configured parameters
- **Stop**: Gracefully stops the current simulation
- **Clear Output**: Resets the output panel

### Error Handling
- User-friendly error dialogs for invalid configurations or simulation errors
- Graceful handling of missing dependencies (e.g., DEAP for evolution)
- Input validation for parameter ranges (e.g., noise 0-0.2, population size 10-500)

## Testing Guide
- **GUI Testing**:
  - Launch GUI: `python main.py --gui`
  - Test all 4 simulation types with various parameter combinations
  - Try different games (PD, Hawk-Dove, Stag Hunt)
  - Test error conditions (invalid parameters, missing dependencies)
  
- **Console Testing**:
  - Auto mode (AI vs AI): `python main.py` → select game=PD, mode=0, strats e.g. TitForTat vs AlwaysDefect
  - Single mode (Human vs AI): mode=1, provide moves for Player 1 (C/D)
  - Multi mode (Human vs Human): mode=2, alternate inputs
  
- **Edge Cases**:
  - Invalid moves: Input invalid action (e.g., 'X') → should raise ValueError
  - Config errors: Modify config.json (e.g., invalid payoffs) → engine should handle gracefully or raise appropriate errors
  - Run tests: `python -m unittest tests.games_test tests.strategies_test tests.engine_test` (or individually; note: discover with default pattern needs test*.py rename for auto)

## Extensibility
- Add new games: Extend `"games"` section in `config.json` with payoffs and valid_actions
- New strategies: Implement subclass of `Strategy` in `strategies.py` and register in `STRATEGY_REGISTRY`
- Future: Integrate DEAP for evolution (via requirements.txt)

## Game Modes
- `0`: Auto (0 humans) - AI vs AI, observer mode
- `1`: Single (1 human) - Human (P1 input) vs AI
- `2`: Multi (2 humans) - Alternating console inputs

## New Simulation Features
Run via `python main.py` and select sim type:

### 1. Single Repeated Match (type=1)
- AI vs AI (e.g., TitForTat vs GrimTrigger)
- Default 100 rounds; optional noise (0-0.2) randomly flips moves
- Prints per-round moves/payoffs/totals + summary (concrete labels e.g., Hawk)
- Example: `...` → detailed console output

### 2. Round-Robin Tournament (type=2)
- All strategies vs all others (incl. self-matches)
- Uses match logic internally (no per-round spam)
- Config: rounds/match (100), repeats (avg), noise
- Outputs ranked leaderboard by total points
- Fast even with repeats

### 3. Evolutionary Simulation (type=3, uses DEAP)
- Population of agents (50-150) evolving strategy genes
- Fitness from tournaments; standard GA (sel/cx/mut)
- Per-gen stats (best/avg fitness, strat freqs)
- Final ranking + winner; optional matplotlib freq plot
- Tuned for speed (short matches, sampling)

## Supported Games
All features (matches, tournaments, evolution) work on any config game:
- **PD** (default): C/D, mutual coop dilemma.
- **HawkDove**: Dove/Hawk, aggression contest (mixed ESS).
- **StagHunt**: Stag/Hare, coordination risk.
Select in menu; outputs use game-specific labels; strats map semantically (C=coop-like=valid[0], D=defect-like=valid[1]).

## Updated Testing Guide
- **New Features Console Tests** (use venv for DEAP/numpy/matplotlib):
  - Repeated: sim=1, strats=TitForTat/AlwaysDefect, noise=0.1
  - Tournament: sim=2, repeats=1
  - Evo: sim=3, pop=50, gens=20 (check plot/stats)
- **Batch/CLI Tests**: `python main.py -f configs/single-match-PD.json` (check output); invalid file errors
- **Edge Cases**: noise>0.2 error, small pop for evo, invalid strats, missing DEAP, bad batch config
- Unit tests now cover: `venv/bin/python -m unittest tests.games_test tests.strategies_test tests.engine_test`
  (evo test auto-skips if DEAP absent; other tests pass on base Python)
- Always run in venv: `source venv/bin/activate && python main.py` (or `venv/bin/python main.py`)
  - Fixes ModuleNotFoundError for deap; see requirements.txt setup

## Batch Mode (Non-Interactive)
CLI for automation:
- `python main.py -f configs/single-match-PD.json` (or `run -f`)
- `python main.py -f configs/tournament-all.yaml`
- `python main.py -f configs/evolution-hawkedove.json`
- Supports abbrev games , full specs; see configs/ examples , parser in engine.py

## Project Structure

### Core Files
- **main.py**: Entry point with CLI argument parsing (--gui, -f/--file flags)
- **engine.py**: Game theory simulation engine with all simulation logic
- **games.py**: Game class and configuration parsing
- **gui.py**: Graphical user interface using tkinter (NEW)

### Strategy System
- **strategies/**: Dynamic strategy loading system
  - **system/**: Built-in strategies (AlwaysCooperate, AlwaysDefect, TitForTat, GrimTrigger)
  - **custom/**: User-defined strategies (e.g., ForgivingTitForTat)
  - **registry.py**: Auto-discovery and loading mechanism

### Configuration & Tests
- **config.json**: Game definitions and default settings
- **configs/**: Example batch configuration files
- **tests/**: Unit tests for engine, games, and strategies

## Extensibility
- Add new games: Extend `"games"` section in `config.json` with payoffs and valid_actions
- **Folder-based strategies**: 
  - system/ : built-in (AlwaysCooperate etc.; auto-loaded)
  - custom/ : user strategies (e.g., ForgivingTitForTat.py ; auto-discovered)
  - Startup: dynamic registry via pkgutil/importlib (see strategies/registry.py)
  - Menu: full list , name/# select ; duplicates/errors skipped
- **GUI Customization**: Modify gui.py to add new widgets, parameter types, or visualization
- DEAP evolution: Customize toolbox/ fitness in engine.evolutionary_simulation for advanced (e.g., more complex GA)
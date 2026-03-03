# EvoArena: Java Game Theory Simulator

## Overview
EvoArena is a Java port of the Python game theory simulator. It supports single (human vs AI), multi (human vs human), and auto (AI vs AI) modes. Currently implements Prisoner's Dilemma (PD), Hawk-Dove, and Stag Hunt games, with extensibility for additional games and strategies via `config.json`.

## Features
- **Games**: Prisoner's Dilemma, Hawk-Dove, Stag Hunt
- **Strategies**: AlwaysCooperate, AlwaysDefect, TitForTat, GrimTrigger, ForgivingTitForTat, StaticSequence, RandomMove
- **Simulation Types**:
  - Basic Game (Human vs AI, Human vs Human, AI vs AI)
  - Single Repeated Match (AI vs AI with noise)
  - Round-Robin Tournament (all strategies vs all)
- **Interfaces**: Console, GUI (Swing), Network (TCP)
- **Configuration**: JSON/YAML config files

## Quick Start

### Build
```bash
mvn clean package
```

### Console Mode (Interactive)
Run the simulator in interactive console mode:
```bash
java -jar target/evo-arena-1.0.0.jar
```

### GUI Mode
Launch the graphical interface:
```bash
java -jar target/evo-arena-1.0.0.jar --gui
```

### Web Mode
Start the embedded web UI:
```bash
java -jar target/evo-arena-1.0.0.jar --web
```

Customize the port (default 8080):
```bash
java -jar target/evo-arena-1.0.0.jar --web --port 9090
```

### Network Mode
Start as server:
```bash
java -jar target/evo-arena-1.0.0.jar --server --port 5000
```

Connect as client:
```bash
java -jar target/evo-arena-1.0.0.jar --client --host 127.0.0.1 --port 5000
```

### Batch Mode
Run simulations from configuration files:
```bash
java -jar target/evo-arena-1.0.0.jar -f config.json
```

## Project Structure

```
evo-arena-java/
├── pom.xml                          # Maven configuration
├── src/
│   ├── main/java/com/evoarena/
│   │   ├── EvoArenaApplication.java # Main entry point
│   │   ├── config/                  # Configuration classes
│   │   │   ├── AppConfig.java
│   │   │   ├── ConfigLoader.java
│   │   │   └── GameConfig.java
│   │   ├── engine/                  # Simulation engine
│   │   │   └── GameTheoryEngine.java
│   │   ├── game/                    # Game models
│   │   │   ├── Game.java
│   │   │   └── Tuple2.java
│   │   ├── gui/                     # Swing GUI
│   │   │   └── EvoArenaGUI.java
│   │   ├── network/                 # Network support
│   │   │   ├── MessageFraming.java
│   │   │   ├── NetworkGameClient.java
│   │   │   └── NetworkGameServer.java
│   │   └── strategy/                # Strategy implementations
│   │       ├── AlwaysCooperate.java
│   │       ├── AlwaysDefect.java
│   │       ├── ForgivingTitForTat.java
│   │       ├── GrimTrigger.java
│   │       ├── RandomMove.java
│   │       ├── StaticSequence.java
│   │       ├── Strategy.java
│   │       ├── TitForTat.java
│   │       └── registry/
│   │           └── StrategyRegistry.java
│   ├── main/resources/
│   │   └── config.json              # Default configuration
│   └── test/java/com/evoarena/
│       ├── GameTest.java
│       └── StrategyTest.java
```

## Configuration

The `config.json` file defines games with their payoff matrices:

```json
{
  "games": {
    "PD": {
      "payoffs": {
        "('C', 'C')": [3, 3],
        "('C', 'D')": [0, 5],
        "('D', 'C')": [5, 0],
        "('D', 'D')": [1, 1]
      },
      "valid_actions": ["C", "D"],
      "description": "Prisoner's Dilemma"
    }
  },
  "default_rounds": 10
}
```

## Game Modes
- `0`: Auto (0 humans) - AI vs AI, observer mode
- `1`: Single (1 human) - Human (P1 input) vs AI
- `2`: Multi (2 humans) - Alternating console inputs

## Extensibility

### Adding New Strategies
Create a class extending `Strategy`:

```java
public class MyStrategy extends Strategy {
    @Override
    public String decide(List<String> opponentHistory) {
        // Return 'C' or 'D'
        return "C";
    }
}
```

Then register it in `StrategyRegistry`.

### Adding New Games
Add a new game definition to `config.json` with payoffs and valid actions.

## Testing

Run tests with Maven:
```bash
mvn test
```

## Dependencies
- Jackson (JSON processing)
- SnakeYAML (YAML processing)
- JFreeChart (plotting)
- Jetty (web server - embedded)
- JUnit 5 (testing)

## License
This is a port of the original Python EvoArena project.
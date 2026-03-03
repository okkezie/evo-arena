package com.evoarena;

import com.evoarena.engine.GameTheoryEngine;
import com.evoarena.game.Game;
import com.evoarena.game.Tuple2;
import com.evoarena.gui.EvoArenaGUI;
import com.evoarena.network.NetworkGameClient;
import com.evoarena.network.NetworkGameServer;
import com.evoarena.strategy.Strategy;

import java.io.IOException;
import java.util.*;

/**
 * Main entry point for EvoArena game theory simulator.
 * Supports console mode, GUI mode, and network mode.
 */
public class EvoArenaApplication {
    
    public static void main(String[] args) {
        // Parse arguments
        boolean guiMode = false;
        boolean webMode = false;
        boolean serverMode = false;
        boolean clientMode = false;
        String configFile = null;
        String host = "127.0.0.1";
        int port = 0;
        
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--gui":
                    guiMode = true;
                    break;
                case "--web":
                    webMode = true;
                    break;
                case "--server":
                    serverMode = true;
                    break;
                case "--client":
                    clientMode = true;
                    break;
                case "-f":
                case "--file":
                    if (i + 1 < args.length) {
                        configFile = args[++i];
                    }
                    break;
                case "--host":
                    if (i + 1 < args.length) {
                        host = args[++i];
                    }
                    break;
                case "--port":
                    if (i + 1 < args.length) {
                        port = Integer.parseInt(args[++i]);
                    }
                    break;
            }
        }
        
        try {
            if (guiMode) {
                launchGUI();
            } else if (webMode) {
                launchWeb(port);
            } else if (serverMode) {
                runNetworkServer(host, port);
            } else if (clientMode) {
                runNetworkClient(host, port);
            } else if (configFile != null) {
                runBatch(configFile);
            } else {
                runInteractive();
            }
        } catch (Exception e) {
            System.err.println("Error: " + e.getMessage());
            e.printStackTrace();
            System.exit(1);
        }
    }
    
    private static void launchGUI() {
        System.out.println("=== EvoArena: Launching GUI Mode ===");
        javax.swing.SwingUtilities.invokeLater(() -> {
            try {
                EvoArenaGUI gui = new EvoArenaGUI();
                gui.setVisible(true);
            } catch (Exception e) {
                System.err.println("Failed to launch GUI: " + e.getMessage());
                e.printStackTrace();
            }
        });
    }
    
    private static void launchWeb(int port) {
        System.out.println("=== EvoArena: Launching Web Mode ===");
        int resolvedPort = port == 0 ? 8080 : port;
        com.evoarena.web.EvoArenaWebServer.launch(resolvedPort);
    }
    
    private static void runBatch(String configFile) throws IOException {
        System.out.println("=== EvoArena Batch Mode: " + configFile + " ===");
        GameTheoryEngine engine = new GameTheoryEngine();
        // TODO: Implement batch config loading and execution
        System.out.println("Batch mode not yet fully implemented");
    }
    
    private static void runInteractive() throws IOException {
        System.out.println("=== EvoArena: Game Theory Simulator (Interactive) ===");
        GameTheoryEngine engine = new GameTheoryEngine();
        Scanner scanner = new Scanner(System.in);
        
        // Game selection
        List<String> availableGames = new ArrayList<>(engine.getGames().keySet());
        System.out.println("Available games: " + availableGames);
        System.out.print("Select game (default: PD): ");
        String gameName = scanner.nextLine().trim();
        if (gameName.isEmpty()) {
            gameName = "PD";
        }
        
        // Normalize and validate
        gameName = engine.normalizeGameName(gameName);
        if (!engine.getGames().containsKey(gameName)) {
            System.out.println("Invalid game '" + gameName + "'. Defaulting to PD.");
            gameName = "PD";
        }
        
        Game game = engine.getGames().get(gameName);
        System.out.println("\nSelected Game: " + gameName + " - " + game.getDescription());
        
        // Simulation type selection
        System.out.println("\nSimulation Types:");
        System.out.println("  0 = Basic Game (human vs AI, multi-human; original modes)");
        System.out.println("  1 = Single Repeated Match (AI vs AI, defaults 100 rounds)");
        System.out.println("  2 = Round-Robin Tournament (all strats vs all, ranked)");
        System.out.print("Select sim type (default: 0): ");
        String simInput = scanner.nextLine().trim();
        int simType = simInput.isEmpty() ? 0 : Integer.parseInt(simInput);
        
        List<String> availableStrats = engine.getStrategyNames();
        System.out.println("\nAvailable strategies: " + availableStrats);
        
        try {
            switch (simType) {
                case 0:
                    runBasicGame(engine, gameName, scanner);
                    break;
                case 1:
                    runRepeatedMatch(engine, gameName, scanner);
                    break;
                case 2:
                    runTournament(engine, gameName, scanner);
                    break;
                default:
                    System.out.println("Invalid sim type.");
            }
        } catch (Exception e) {
            System.err.println("\nError: " + e.getMessage());
        }
    }
    
    private static void runBasicGame(GameTheoryEngine engine, String gameName, Scanner scanner) {
        System.out.println("\nBasic Modes (for humans):");
        System.out.println("  0 = Auto (AI vs AI)");
        System.out.println("  1 = Single (human vs AI)");
        System.out.println("  2 = Multi (human vs human)");
        System.out.print("Select basic mode (default: 0): ");
        String modeInput = scanner.nextLine().trim();
        int mode = modeInput.isEmpty() ? 0 : Integer.parseInt(modeInput);
        
        String strat1Name = null, strat2Name = null;
        Map<String, Object> strat1Args = null;
        Map<String, Object> strat2Args = null;

        if (mode == 0) {
            System.out.print("Strategy 1: ");
            strat1Name = scanner.nextLine().trim();
            System.out.print("Strategy 2: ");
            strat2Name = scanner.nextLine().trim();
        } else if (mode == 1) {
            System.out.print("AI Strategy: ");
            strat2Name = scanner.nextLine().trim();
        }

        System.out.print("Rounds (default: " + engine.getDefaultRounds() + "): ");
        String roundsInput = scanner.nextLine().trim();
        Integer rounds = roundsInput.isEmpty() ? null : Integer.parseInt(roundsInput);
        int resolvedRounds = rounds != null ? rounds : engine.getDefaultRounds();

        Game game = engine.getGames().get(gameName);

        if ("StaticSequence".equals(strat1Name)) {
            System.out.print("Enter Strategy 1 move sequence (comma-separated, " + resolvedRounds + " moves): ");
            String raw = scanner.nextLine().trim();
            List<String> sequence = parseSequence(engine, game, raw, resolvedRounds);
            strat1Args = new HashMap<>();
            strat1Args.put("sequence", sequence);
        }

        if ("StaticSequence".equals(strat2Name)) {
            System.out.print("Enter Strategy 2 move sequence (comma-separated, " + resolvedRounds + " moves): ");
            String raw = scanner.nextLine().trim();
            List<String> sequence = parseSequence(engine, game, raw, resolvedRounds);
            strat2Args = new HashMap<>();
            strat2Args.put("sequence", sequence);
        }

        System.out.println("\nStarting basic game...");
        engine.playGame(gameName, mode, strat1Name, strat2Name, rounds, null, null, null, strat1Args, strat2Args, null, null);
    }
    
    private static void runRepeatedMatch(GameTheoryEngine engine, String gameName, Scanner scanner) {
        System.out.print("Strategy 1: ");
        String strat1 = scanner.nextLine().trim();
        System.out.print("Strategy 2: ");
        String strat2 = scanner.nextLine().trim();
        System.out.print("Rounds (default: 100): ");
        String roundsInput = scanner.nextLine().trim();
        int rounds = roundsInput.isEmpty() ? 100 : Integer.parseInt(roundsInput);
        System.out.print("Noise prob (0-0.2, default 0): ");
        String noiseInput = scanner.nextLine().trim();
        double noise = noiseInput.isEmpty() ? 0.0 : Double.parseDouble(noiseInput);
        
        System.out.println("\nStarting repeated match...");
        engine.repeatedMatch(gameName, strat1, strat2, rounds, noise);
    }
    
    private static void runTournament(GameTheoryEngine engine, String gameName, Scanner scanner) {
        System.out.print("Rounds per match (default: 100): ");
        String roundsInput = scanner.nextLine().trim();
        int rounds = roundsInput.isEmpty() ? 100 : Integer.parseInt(roundsInput);
        System.out.print("Repeats for averaging (default: 1): ");
        String repeatsInput = scanner.nextLine().trim();
        int repeats = repeatsInput.isEmpty() ? 1 : Integer.parseInt(repeatsInput);
        System.out.print("Noise (0-0.2, default 0): ");
        String noiseInput = scanner.nextLine().trim();
        double noise = noiseInput.isEmpty() ? 0.0 : Double.parseDouble(noiseInput);
        
        System.out.println("\nStarting tournament...");
        engine.roundRobinTournament(gameName, rounds, repeats, noise);
    }
    
    private static void runNetworkServer(String host, int port) throws IOException {
        System.out.println("=== EvoArena: Network Game Server Mode ===");
        GameTheoryEngine engine = new GameTheoryEngine();
        Scanner scanner = new Scanner(System.in);

        List<String> availableGames = new ArrayList<>(engine.getGames().keySet());
        System.out.println("Available games: " + availableGames);
        System.out.print("Select game (default: PD): ");
        String gameName = scanner.nextLine().trim();
        if (gameName.isEmpty()) {
            gameName = "PD";
        }
        gameName = engine.normalizeGameName(gameName);
        if (!engine.getGames().containsKey(gameName)) {
            System.out.println("Invalid game '" + gameName + "'. Defaulting to PD.");
            gameName = "PD";
        }

        Game game = engine.getGames().get(gameName);
        System.out.println("Selected Game: " + gameName + " - " + game.getDescription());

        System.out.println("\nSelect your player type:");
        System.out.println("  1 = Human");
        System.out.println("  2 = AI");
        String playerInput = scanner.nextLine().trim();
        boolean serverIsAi = "2".equals(playerInput);

        System.out.print("Rounds (default: " + engine.getDefaultRounds() + "): ");
        String roundsInput = scanner.nextLine().trim();
        int rounds = roundsInput.isEmpty() ? engine.getDefaultRounds() : Integer.parseInt(roundsInput);

        String strat1Name = null;
        Map<String, Object> strat1Args = new HashMap<>();
        if (serverIsAi) {
            List<String> availableStrats = engine.getStrategyNames();
            System.out.println("Available strategies: " + availableStrats);
            System.out.print("Select strategy: ");
            strat1Name = scanner.nextLine().trim();
            if (strat1Name.isEmpty()) {
                strat1Name = availableStrats.get(0);
            }
            if (!availableStrats.contains(strat1Name)) {
                System.out.println("Invalid strategy. Defaulting to " + availableStrats.get(0));
                strat1Name = availableStrats.get(0);
            }
            if ("StaticSequence".equals(strat1Name)) {
                System.out.print("Enter move sequence (comma-separated, " + rounds + " moves): ");
                String raw = scanner.nextLine().trim();
                List<String> sequence = parseSequence(engine, game, raw, rounds);
                strat1Args.put("sequence", sequence);
            }
        }

        NetworkGameServer server = new NetworkGameServer(host, port);
        server.start();
        System.out.println("\nShare these details with the client:");
        System.out.println("Host: " + server.getHost());
        System.out.println("Port: " + server.getPort());
        System.out.println("Session ID: " + server.getSessionId());

        server.waitForClient();
        System.out.println("\nPerforming handshake...");

        Map<String, Object> config = new HashMap<>();
        config.put("type", "CONFIG");
        config.put("game_name", gameName);
        config.put("rounds", rounds);
        config.put("strat1_name", strat1Name);
        config.put("strat1_args", strat1Args);
        config.put("server_player_type", serverIsAi ? "AI" : "Human");
        config.put("available_strats", engine.getStrategyNames());
        config.put("valid_actions", game.getValidActions());
        server.sendMessage(config);

        Map<String, Object> ready = server.receiveMessage();
        if (ready == null || !"READY".equals(ready.get("type"))) {
            System.out.println("Client handshake failed.");
            server.close();
            return;
        }

        String clientPlayerType = String.valueOf(ready.getOrDefault("client_player_type", "Human"));
        String strat2Name = ready.get("strat2_name") != null ? ready.get("strat2_name").toString() : null;
        @SuppressWarnings("unchecked")
        Map<String, Object> strat2Args = (Map<String, Object>) ready.getOrDefault("strat2_args", new HashMap<>());

        Strategy strat1 = serverIsAi && strat1Name != null ? engine.getStrategy(strat1Name, strat1Args) : null;
        List<String> p1History = new ArrayList<>();
        List<String> p2History = new ArrayList<>();

        int p1Score = 0;
        int p2Score = 0;

        System.out.println("\nStarting Network Game...");
        for (int round = 1; round <= rounds; round++) {
            String p1Move;
            if (serverIsAi && strat1 != null) {
                String abstractMove = strat1.decide(p2History);
                p1Move = engine.abstractToConcrete(game, abstractMove);
            } else {
                p1Move = engine.getHumanMove(game, "1");
            }

            server.sendMessage(Map.of("type", "REQUEST_MOVE"));
            Map<String, Object> moveMsg = server.receiveMessage();
            if (moveMsg == null || !"MOVE".equals(moveMsg.get("type"))) {
                System.out.println("Failed to get move from client.");
                break;
            }
            String p2Move = moveMsg.get("move").toString();

            Tuple2<Integer, Integer> payoff = game.getPayoff(p1Move, p2Move);
            p1Score += payoff.getFirst();
            p2Score += payoff.getSecond();

            if (serverIsAi && strat1 != null) {
                p1History.add(engine.concreteToAbstract(game, p1Move));
                p2History.add(engine.concreteToAbstract(game, p2Move));
            }

            Map<String, Object> result = new HashMap<>();
            result.put("round", round);
            result.put("p1_move", p1Move);
            result.put("p2_move", p2Move);
            result.put("payoff", payoff);
            result.put("scores", new Tuple2<>(p1Score, p2Score));

            server.sendMessage(Map.of("type", "ROUND_RESULT", "result", result));
            System.out.println("Round " + round + ": P1=" + p1Move + ", P2=" + p2Move +
                " | Scores=(P1:" + p1Score + ", P2:" + p2Score + ")");
        }

        server.sendMessage(Map.of("type", "GAME_OVER", "scores", new Tuple2<>(p1Score, p2Score)));
        System.out.println("Game Over. Final Scores: P1=" + p1Score + ", P2=" + p2Score);
        server.close();
    }

    private static void runNetworkClient(String host, int port) throws IOException {
        System.out.println("=== EvoArena: Network Game Client Mode ===");
        GameTheoryEngine engine = new GameTheoryEngine();
        Scanner scanner = new Scanner(System.in);

        if (port == 0) {
            System.out.print("Enter server port: ");
            port = Integer.parseInt(scanner.nextLine().trim());
        }

        NetworkGameClient client = new NetworkGameClient();
        client.connect(host, port);
        if (!client.isConnected()) {
            System.out.println("Failed to connect to server.");
            return;
        }

        System.out.println("Waiting for game config...");
        Map<String, Object> config = client.receiveMessage();
        if (config == null || !"CONFIG".equals(config.get("type"))) {
            System.out.println("Invalid server handshake.");
            client.close();
            return;
        }

        String gameName = config.get("game_name").toString();
        int rounds = ((Number) config.get("rounds")).intValue();
        Game game = engine.getGames().get(gameName);
        String serverPlayerType = String.valueOf(config.getOrDefault("server_player_type", "Human"));
        String strat1Name = config.get("strat1_name") != null ? config.get("strat1_name").toString() : "Unknown";

        System.out.println("Joined Game: " + gameName + " (Rounds: " + rounds + ")");
        if ("AI".equals(serverPlayerType)) {
            System.out.println("Opponent is playing as AI (" + strat1Name + ").");
        } else {
            System.out.println("Opponent is playing as Human.");
        }

        System.out.println("\nSelect your player type:");
        System.out.println("  1 = Human");
        System.out.println("  2 = AI");
        String playerInput = scanner.nextLine().trim();
        boolean clientIsAi = "2".equals(playerInput);

        String strat2Name = null;
        Map<String, Object> strat2Args = new HashMap<>();
        Strategy strat2 = null;
        List<String> p1History = new ArrayList<>();
        List<String> p2History = new ArrayList<>();

        if (clientIsAi) {
            @SuppressWarnings("unchecked")
            List<String> availableStrats = (List<String>) config.getOrDefault("available_strats", engine.getStrategyNames());
            System.out.println("Available strategies: " + availableStrats);
            System.out.print("Select strategy: ");
            strat2Name = scanner.nextLine().trim();
            if (strat2Name.isEmpty()) {
                strat2Name = availableStrats.get(0);
            }
            if (!availableStrats.contains(strat2Name)) {
                System.out.println("Invalid strategy. Defaulting to " + availableStrats.get(0));
                strat2Name = availableStrats.get(0);
            }
            if ("StaticSequence".equals(strat2Name)) {
                System.out.print("Enter move sequence (comma-separated, " + rounds + " moves): ");
                String raw = scanner.nextLine().trim();
                List<String> sequence = parseSequence(engine, game, raw, rounds);
                strat2Args.put("sequence", sequence);
            }
            strat2 = engine.getStrategy(strat2Name, strat2Args);
        }

        Map<String, Object> ready = new HashMap<>();
        ready.put("type", "READY");
        ready.put("strat2_name", strat2Name);
        ready.put("strat2_args", strat2Args);
        ready.put("client_player_type", clientIsAi ? "AI" : "Human");
        client.sendMessage(ready);

        try {
            while (true) {
                Map<String, Object> msg = client.receiveMessage();
                if (msg == null) {
                    break;
                }
                String type = msg.get("type").toString();
                if ("REQUEST_MOVE".equals(type)) {
                    String move;
                    if (clientIsAi && strat2 != null) {
                        String abstractMove = strat2.decide(p1History);
                        move = engine.abstractToConcrete(game, abstractMove);
                        System.out.println("AI (" + strat2Name + ") plays: " + move);
                    } else {
                        move = engine.getHumanMove(game, "2 (You)");
                    }
                    client.sendMessage(Map.of("type", "MOVE", "move", move));
                } else if ("ROUND_RESULT".equals(type)) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> result = (Map<String, Object>) msg.get("result");
                    String p1Move = result.get("p1_move").toString();
                    String p2Move = result.get("p2_move").toString();
                    if (clientIsAi && strat2 != null) {
                        p1History.add(engine.concreteToAbstract(game, p1Move));
                        p2History.add(engine.concreteToAbstract(game, p2Move));
                    }
                    System.out.println("Round " + result.get("round") + ": P1=" + p1Move + ", P2=" + p2Move +
                        " | Scores=" + result.get("scores"));
                } else if ("GAME_OVER".equals(type)) {
                    System.out.println("Game Over. Scores: " + msg.get("scores"));
                    break;
                } else if ("ERROR".equals(type)) {
                    System.out.println("Server error: " + msg.get("message"));
                    break;
                }
            }
        } finally {
            client.close();
        }
    }

    private static List<String> parseSequence(GameTheoryEngine engine, Game game, String raw, int rounds) {
        if (raw == null || raw.trim().isEmpty()) {
            System.out.println("Sequence required for StaticSequence.");
            return Collections.emptyList();
        }
        List<String> abstractMoves = new ArrayList<>();
        List<String> valid = game.getValidActions();
        String[] parts = raw.split(",");
        for (String part : parts) {
            String trimmed = part.trim();
            if (trimmed.isEmpty()) {
                continue;
            }
            String lower = trimmed.toLowerCase();
            String concrete;
            if (valid.stream().anyMatch(v -> v.equalsIgnoreCase(trimmed))) {
                concrete = valid.stream().filter(v -> v.equalsIgnoreCase(trimmed)).findFirst().orElse(valid.get(0));
            } else if ("c".equals(lower) || "d".equals(lower)) {
                concrete = engine.abstractToConcrete(game, trimmed.toUpperCase());
            } else {
                throw new IllegalArgumentException("Invalid move in sequence: " + trimmed);
            }
            abstractMoves.add(engine.concreteToAbstract(game, concrete));
        }
        if (rounds > 0 && abstractMoves.size() != rounds) {
            throw new IllegalArgumentException("Sequence must contain exactly " + rounds + " moves.");
        }
        return abstractMoves;
    }
}

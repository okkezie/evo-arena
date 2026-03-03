package com.evoarena.engine;

import com.evoarena.config.AppConfig;
import com.evoarena.config.ConfigLoader;
import com.evoarena.config.GameConfig;
import com.evoarena.game.Game;
import com.evoarena.game.Tuple2;
import com.evoarena.strategy.*;
import com.evoarena.strategy.registry.StrategyRegistry;

import java.io.IOException;
import java.util.*;
import java.util.function.BiFunction;
import java.util.function.Consumer;

/**
 * Config-driven engine for game theory simulations.
 * Supports auto (AI vs AI), single (human vs AI), multi (human vs human) modes.
 */
public class GameTheoryEngine {
    
    private final Map<String, Game> games;
    private final List<String> strategyNames;
    private final int defaultRounds;
    
    // Game abbreviation mapping for normalization
    private static final Map<String, String> GAME_ABBREV_MAP = new HashMap<>();
    static {
        GAME_ABBREV_MAP.put("pd", "PD");
        GAME_ABBREV_MAP.put("prisoners", "PD");
        GAME_ABBREV_MAP.put("prisonersdilemma", "PD");
        GAME_ABBREV_MAP.put("hd", "HawkDove");
        GAME_ABBREV_MAP.put("hawkdove", "HawkDove");
        GAME_ABBREV_MAP.put("hawk", "HawkDove");
        GAME_ABBREV_MAP.put("dove", "HawkDove");
        GAME_ABBREV_MAP.put("sh", "StagHunt");
        GAME_ABBREV_MAP.put("stag", "StagHunt");
        GAME_ABBREV_MAP.put("staghunt", "StagHunt");
        GAME_ABBREV_MAP.put("stag-hunt", "StagHunt");
        GAME_ABBREV_MAP.put("hare", "StagHunt");
    }
    
    public GameTheoryEngine(String configPath) throws IOException {
        ConfigLoader loader = new ConfigLoader();
        AppConfig config;
        
        if (configPath == null) {
            // Try to load from classpath
            try {
                config = loader.loadConfigFromResource("config.json");
            } catch (IOException e) {
                // Create default config
                config = createDefaultConfig();
            }
        } else {
            config = loader.loadConfig(configPath);
        }
        
        this.games = new HashMap<>();
        for (Map.Entry<String, GameConfig> entry : config.getGames().entrySet()) {
            this.games.put(entry.getKey(), Game.fromConfig(entry.getValue()));
        }
        
        this.strategyNames = StrategyRegistry.getAvailableStrategies();
        this.defaultRounds = config.getDefaultRounds();
    }
    
    public GameTheoryEngine() throws IOException {
        this(null);
    }
    
    private AppConfig createDefaultConfig() {
        // Create default PD, HawkDove, StagHunt config
        AppConfig config = new AppConfig();
        Map<String, GameConfig> games = new HashMap<>();
        
        // PD
        GameConfig pd = new GameConfig();
        pd.setName("PD");
        pd.setValidActions(Arrays.asList("C", "D"));
        pd.setDescription("Prisoner's Dilemma: Classic dilemma where mutual cooperation pays but defection tempts individually.");
        Map<String, List<Integer>> pdPayoffs = new HashMap<>();
        pdPayoffs.put("('C', 'C')", Arrays.asList(3, 3));
        pdPayoffs.put("('C', 'D')", Arrays.asList(0, 5));
        pdPayoffs.put("('D', 'C')", Arrays.asList(5, 0));
        pdPayoffs.put("('D', 'D')", Arrays.asList(1, 1));
        pd.setPayoffs(pdPayoffs);
        games.put("PD", pd);
        
        // HawkDove
        GameConfig hd = new GameConfig();
        hd.setName("HawkDove");
        hd.setValidActions(Arrays.asList("Dove", "Hawk"));
        hd.setDescription("Hawk-Dove (Chicken): Resource contest; Dove=cooperate-like (share), Hawk=defect-like (aggress, risky).");
        Map<String, List<Integer>> hdPayoffs = new HashMap<>();
        hdPayoffs.put("('Dove', 'Dove')", Arrays.asList(2, 2));
        hdPayoffs.put("('Dove', 'Hawk')", Arrays.asList(1, 3));
        hdPayoffs.put("('Hawk', 'Dove')", Arrays.asList(3, 1));
        hdPayoffs.put("('Hawk', 'Hawk')", Arrays.asList(0, 0));
        hd.setPayoffs(hdPayoffs);
        games.put("HawkDove", hd);
        
        // StagHunt
        GameConfig sh = new GameConfig();
        sh.setName("StagHunt");
        sh.setValidActions(Arrays.asList("Stag", "Hare"));
        sh.setDescription("Stag Hunt: Coordination game; Stag=cooperate-like (high mutual), Hare=defect-like (safe solo).");
        Map<String, List<Integer>> shPayoffs = new HashMap<>();
        shPayoffs.put("('Stag', 'Stag')", Arrays.asList(5, 5));
        shPayoffs.put("('Stag', 'Hare')", Arrays.asList(0, 3));
        shPayoffs.put("('Hare', 'Stag')", Arrays.asList(3, 0));
        shPayoffs.put("('Hare', 'Hare')", Arrays.asList(3, 3));
        sh.setPayoffs(shPayoffs);
        games.put("StagHunt", sh);
        
        config.setGames(games);
        config.setDefaultRounds(10);
        return config;
    }
    
    public Strategy getStrategy(String name) {
        if ("StaticSequence".equals(name)) {
            throw new IllegalArgumentException("StaticSequence requires a sequence parameter. Use createStaticSequence instead.");
        }
        return StrategyRegistry.getStrategy(name);
    }
    
    public Strategy getStrategy(String name, Map<String, Object> args) {
        if ("StaticSequence".equals(name) && args != null && args.containsKey("sequence")) {
            @SuppressWarnings("unchecked")
            List<String> sequence = (List<String>) args.get("sequence");
            return StrategyRegistry.createStaticSequence(sequence);
        }
        return getStrategy(name);
    }
    
    /**
     * Get a human move via console input.
     */
    public String getHumanMove(Game game, String player) {
        Scanner scanner = new Scanner(System.in);
        while (true) {
            System.out.print("Player " + player + "'s move " + game.getValidActions() + ": ");
            String move = scanner.nextLine().trim();
            // Capitalize first letter
            if (!move.isEmpty()) {
                move = move.substring(0, 1).toUpperCase() + move.substring(1).toLowerCase();
            }
            try {
                game.validateMove(move);
                return move;
            } catch (IllegalArgumentException e) {
                System.out.println("Error: " + e.getMessage() + ". Try again.");
            }
        }
    }
    
    /**
     * Get strategy move with optional noise.
     */
    public String noisyDecide(Strategy strategy, List<String> opponentHistory, double noise) {
        if (noise < 0 || noise > 0.2) {
            throw new IllegalArgumentException("Noise must be in [0, 0.2] for realistic error rates.");
        }
        String move = strategy.decide(opponentHistory);
        if (noise > 0 && Math.random() < noise) {
            return "D".equals(move) ? "C" : "D";
        }
        return move;
    }
    
    /**
     * Map abstract move ('C'/'D') to game-specific concrete move.
     */
    public String abstractToConcrete(Game game, String abstractMove) {
        List<String> actions = game.getValidActions();
        if ("C".equals(abstractMove)) {
            return actions.get(0);
        } else if ("D".equals(abstractMove)) {
            return actions.get(1);
        }
        throw new IllegalArgumentException("Invalid abstract move: " + abstractMove);
    }
    
    /**
     * Map concrete move to abstract ('C'/'D').
     */
    public String concreteToAbstract(Game game, String concreteMove) {
        List<String> actions = game.getValidActions();
        if (actions.get(0).equals(concreteMove)) {
            return "C";
        } else if (actions.get(1).equals(concreteMove)) {
            return "D";
        }
        throw new IllegalArgumentException("Invalid concrete move: " + concreteMove + " for game actions " + actions);
    }
    
    public Map<String, Object> playMatch(String strat1Name, String strat2Name, String gameName, 
                                         int rounds, double noise, boolean verbose) {
        Game game = games.get(gameName);
        if (game == null) {
            throw new IllegalArgumentException("Unknown game: " + gameName);
        }
        
        Strategy strat1 = getStrategy(strat1Name);
        Strategy strat2 = getStrategy(strat2Name);
        
        List<String> p1Moves = new ArrayList<>();
        List<String> p2Moves = new ArrayList<>();
        List<String> p1OppHistoryAbstract = new ArrayList<>();
        List<String> p2OppHistoryAbstract = new ArrayList<>();
        List<Tuple2<String, String>> moveHistory = new ArrayList<>();
        int p1Score = 0;
        int p2Score = 0;
        
        if (verbose) {
            System.out.println("\n=== Match: " + strat1Name + " vs " + strat2Name + 
                " | Rounds: " + rounds + " | Noise: " + noise + " | Game: " + gameName + " ===");
            System.out.println(game.getDescription());
        }
        
        for (int roundNum = 1; roundNum <= rounds; roundNum++) {
            String abstractP1 = noisyDecide(strat1, p1OppHistoryAbstract, noise);
            String p1Move = abstractToConcrete(game, abstractP1);
            String abstractP2 = noisyDecide(strat2, p2OppHistoryAbstract, noise);
            String p2Move = abstractToConcrete(game, abstractP2);
            
            p1Moves.add(p1Move);
            p2Moves.add(p2Move);
            moveHistory.add(new Tuple2<>(p1Move, p2Move));
            
            Tuple2<Integer, Integer> payoff = game.getPayoff(p1Move, p2Move);
            p1Score += payoff.getFirst();
            p2Score += payoff.getSecond();
            
            p1OppHistoryAbstract.add(abstractP2);
            p2OppHistoryAbstract.add(abstractP1);
            
            if (verbose) {
                System.out.printf("Round %d: P1=%s(%s), P2=%s(%s) | Payoffs=(%d, %d) | Scores=(P1:%d, P2:%d)%n",
                    roundNum, p1Move, strat1Name, p2Move, strat2Name, 
                    payoff.getFirst(), payoff.getSecond(), p1Score, p2Score);
            }
        }
        
        if (verbose) {
            System.out.println("\n=== Match Over === Final: " + strat1Name + "=" + p1Score + ", " + strat2Name + "=" + p2Score);
        }
        
        // Build score history
        List<Tuple2<Integer, Integer>> scoreHistory = new ArrayList<>();
        int runningP1 = 0, runningP2 = 0;
        for (Tuple2<String, String> move : moveHistory) {
            Tuple2<Integer, Integer> payoff = game.getPayoff(move.getFirst(), move.getSecond());
            runningP1 += payoff.getFirst();
            runningP2 += payoff.getSecond();
            scoreHistory.add(new Tuple2<>(runningP1, runningP2));
        }
        
        Map<String, Object> result = new HashMap<>();
        result.put("scores", new Tuple2<>(p1Score, p2Score));
        result.put("moves", moveHistory);
        result.put("scoreHistory", scoreHistory);
        result.put("strats", new Tuple2<>(strat1Name, strat2Name));
        result.put("rounds", rounds);
        result.put("noise", noise);
        return result;
    }
    
    public Map<String, Object> playGame(String gameName, int mode, String strat1Name, String strat2Name,
                                        Integer rounds, BiFunction<Game, String, String> getP1Move,
                                        BiFunction<Game, String, String> getP2Move,
                                        Consumer<Map<String, Object>> onRoundResult,
                                        Map<String, Object> strat1Args, Map<String, Object> strat2Args,
                                        String p1Label, String p2Label) {
        
        int numRounds = rounds != null ? rounds : defaultRounds;
        Game game = games.get(gameName);
        if (game == null) {
            throw new IllegalArgumentException("Unknown game: " + gameName);
        }
        
        // Default human input functions
        BiFunction<Game, String, String> p1Input = getP1Move != null ? getP1Move : this::getHumanMove;
        BiFunction<Game, String, String> p2Input = getP2Move != null ? getP2Move : this::getHumanMove;
        
        // Load AI strategies if needed
        Strategy strat1 = (mode == 0 && strat1Name != null) ? getStrategy(strat1Name, strat1Args) : null;
        Strategy strat2 = ((mode == 0 || mode == 1) && strat2Name != null) ? getStrategy(strat2Name, strat2Args) : null;
        
        // Validation
        if (mode == 0 && (strat1Name == null || strat2Name == null)) {
            throw new IllegalArgumentException("Auto mode requires both strat1_name and strat2_name");
        }
        if (mode == 1 && strat2Name == null) {
            throw new IllegalArgumentException("Single mode requires strat2_name");
        }
        if (mode < 0 || mode > 2) {
            throw new IllegalArgumentException("Mode must be 0 (auto), 1 (single), 2 (multi)");
        }
        
        System.out.println("\n=== Starting " + gameName + " | Mode: " + mode + " | Rounds: " + numRounds + " ===");
        System.out.println(game.getDescription());
        
        List<String> p1Moves = new ArrayList<>();
        List<String> p2Moves = new ArrayList<>();
        List<String> p1OppHistoryAbstract = new ArrayList<>();
        List<String> p2OppHistoryAbstract = new ArrayList<>();
        List<Tuple2<String, String>> moveHistory = new ArrayList<>();
        int p1Score = 0;
        int p2Score = 0;
        
        if (p1Label != null && p2Label != null) {
            System.out.println(p1Label + " vs " + p2Label);
        } else if (mode == 0) {
            System.out.println("AI1: " + strat1Name + " vs AI2: " + strat2Name);
        } else if (mode == 1) {
            System.out.println("Human (P1) vs AI: " + strat2Name);
        } else {
            System.out.println("Human (P1) vs Human (P2)");
        }
        
        for (int roundNum = 1; roundNum <= numRounds; roundNum++) {
            String p1Move, p2Move;
            String abstractP1 = null, abstractP2 = null;
            
            if (mode == 0) {  // AI vs AI
                abstractP1 = strat1.decide(p2OppHistoryAbstract);
                p1Move = abstractToConcrete(game, abstractP1);
                abstractP2 = strat2.decide(p1OppHistoryAbstract);
                p2Move = abstractToConcrete(game, abstractP2);
            } else if (mode == 1) {  // Human P1 vs AI P2
                p1Move = p1Input.apply(game, "1");
                abstractP1 = concreteToAbstract(game, p1Move);
                abstractP2 = strat2.decide(p1OppHistoryAbstract);
                p2Move = abstractToConcrete(game, abstractP2);
            } else {  // Human vs Human
                p1Move = p1Input.apply(game, "1");
                p2Move = p2Input.apply(game, "2");
            }
            
            p1Moves.add(p1Move);
            p2Moves.add(p2Move);
            moveHistory.add(new Tuple2<>(p1Move, p2Move));
            
            // Update abstract histories for AI
            if (mode == 0 || mode == 1) {
                p2OppHistoryAbstract.add(concreteToAbstract(game, p2Move));
                p1OppHistoryAbstract.add(concreteToAbstract(game, p1Move));
            }
            
            Tuple2<Integer, Integer> payoff = game.getPayoff(p1Move, p2Move);
            p1Score += payoff.getFirst();
            p2Score += payoff.getSecond();
            
            if (onRoundResult != null) {
                Map<String, Object> roundResult = new HashMap<>();
                roundResult.put("round", roundNum);
                roundResult.put("p1_move", p1Move);
                roundResult.put("p2_move", p2Move);
                roundResult.put("payoff", payoff);
                roundResult.put("scores", new Tuple2<>(p1Score, p2Score));
                onRoundResult.accept(roundResult);
            }
            
            System.out.printf("Round %d: P1=%s, P2=%s | Payoffs=(%d, %d) | Scores=(P1:%d, P2:%d)%n",
                roundNum, p1Move, p2Move, payoff.getFirst(), payoff.getSecond(), p1Score, p2Score);
        }
        
        System.out.println("\n=== Game Over === Final Scores: P1=" + p1Score + ", P2=" + p2Score);
        
        // Build score history
        List<Tuple2<Integer, Integer>> scoreHistory = new ArrayList<>();
        int runningP1 = 0, runningP2 = 0;
        for (Tuple2<String, String> move : moveHistory) {
            Tuple2<Integer, Integer> payoff = game.getPayoff(move.getFirst(), move.getSecond());
            runningP1 += payoff.getFirst();
            runningP2 += payoff.getSecond();
            scoreHistory.add(new Tuple2<>(runningP1, runningP2));
        }
        
        Map<String, Object> result = new HashMap<>();
        result.put("scores", new Tuple2<>(p1Score, p2Score));
        result.put("moves", moveHistory);
        result.put("scoreHistory", scoreHistory);
        result.put("strats", new Tuple2<>(strat1Name, strat2Name));
        result.put("rounds", numRounds);
        return result;
    }
    
    // Convenience overloads
    public Map<String, Object> playGame(String gameName, int mode, String strat1Name, String strat2Name, Integer rounds) {
        return playGame(gameName, mode, strat1Name, strat2Name, rounds, null, null, null, null, null, null, null);
    }
    
    public Map<String, Object> repeatedMatch(String gameName, String strat1Name, String strat2Name, 
                                              int rounds, double noise) {
        System.out.println("\n--- Single Repeated Match: " + strat1Name + " vs " + strat2Name + 
            " (rounds=" + rounds + ", noise=" + noise + ") ---");
        int r = rounds > 0 ? rounds : 100;
        double n = Math.max(0.0, Math.min(0.2, noise));
        Map<String, Object> result = playMatch(strat1Name, strat2Name, gameName, r, n, true);
        @SuppressWarnings("unchecked")
        Tuple2<Integer, Integer> scores = (Tuple2<Integer, Integer>) result.get("scores");
        System.out.println("Summary: " + strat1Name + "=" + scores.getFirst() + ", " + 
            strat2Name + "=" + scores.getSecond() + " (over " + r + " rounds)");
        return result;
    }
    
    public Map<String, Object> roundRobinTournament(String gameName, int roundsPerMatch, int repeats, double noise) {
        System.out.println("\n--- Round-Robin Tournament | Rounds/match=" + roundsPerMatch + 
            ", Repeats=" + repeats + ", Noise=" + noise + " ---");
        
        List<String> strats = getNonSequenceStrategies();
        
        Map<String, Double> totalScores = new HashMap<>();
        for (String s : strats) {
            totalScores.put(s, 0.0);
        }
        
        for (int rep = 0; rep < repeats; rep++) {
            for (String s1 : strats) {
                for (String s2 : strats) {
                    Map<String, Object> res = playMatch(s1, s2, gameName, roundsPerMatch, noise, false);
                    @SuppressWarnings("unchecked")
                    Tuple2<Integer, Integer> scores = (Tuple2<Integer, Integer>) res.get("scores");
                    totalScores.put(s1, totalScores.get(s1) + scores.getFirst());
                }
            }
        }
        
        // Rank
        List<Map.Entry<String, Double>> ranked = new ArrayList<>(totalScores.entrySet());
        ranked.sort((a, b) -> Double.compare(b.getValue(), a.getValue()));
        
        System.out.println("\nLeaderboard (total points):");
        int rank = 1;
        for (Map.Entry<String, Double> entry : ranked) {
            System.out.printf("  %d. %s: %.1f points%n", rank++, entry.getKey(), entry.getValue());
        }
        
        Map<String, Object> result = new HashMap<>();
        result.put("totalScores", totalScores);
        result.put("ranking", ranked);
        return result;
    }

    public Map<String, Object> evolutionarySimulation(String gameName, int popSize, int generations,
                                                      int roundsPerMatch, double noise) {
        System.out.println("\n--- Evolutionary Simulation | Pop=" + popSize + ", Gens=" + generations +
            ", Rounds/Match=" + roundsPerMatch + ", Noise=" + noise + " ---");
        List<String> strategies = getNonSequenceStrategies();
        if (strategies.isEmpty()) {
            throw new IllegalStateException("No strategies available for evolution.");
        }

        Map<String, Double> frequencies = new LinkedHashMap<>();
        double initial = 1.0 / strategies.size();
        for (String strat : strategies) {
            frequencies.put(strat, initial);
        }

        List<Map<String, Double>> freqHistory = new ArrayList<>();
        for (int gen = 0; gen < generations; gen++) {
            Map<String, Double> fitness = new HashMap<>();
            for (String s1 : strategies) {
                double score = 0.0;
                for (String s2 : strategies) {
                    Map<String, Object> res = playMatch(s1, s2, gameName, roundsPerMatch, noise, false);
                    @SuppressWarnings("unchecked")
                    Tuple2<Integer, Integer> scores = (Tuple2<Integer, Integer>) res.get("scores");
                    score += scores.getFirst();
                }
                fitness.put(s1, score / strategies.size());
            }

            double total = fitness.values().stream().mapToDouble(Double::doubleValue).sum();
            if (total <= 0) {
                for (String s : strategies) {
                    frequencies.put(s, initial);
                }
            } else {
                for (String s : strategies) {
                    frequencies.put(s, fitness.getOrDefault(s, 0.0) / total);
                }
            }

            freqHistory.add(new LinkedHashMap<>(frequencies));
        }

        List<Map.Entry<String, Double>> ranked = new ArrayList<>(frequencies.entrySet());
        ranked.sort((a, b) -> Double.compare(b.getValue(), a.getValue()));

        Map<String, Object> result = new HashMap<>();
        result.put("freq_history", freqHistory);
        result.put("final_ranking", ranked);
        result.put("winner", ranked.get(0).getKey());
        return result;
    }

    private List<String> getNonSequenceStrategies() {
        List<String> strats = new ArrayList<>();
        for (String s : strategyNames) {
            if (!"StaticSequence".equals(s)) {
                strats.add(s);
            }
        }
        return strats;
    }
    
    public String normalizeGameName(String gameName) {
        String norm = gameName.toLowerCase().replace(" ", "").replace("-", "").replace("_", "").replace("'", "");
        String mapped = GAME_ABBREV_MAP.get(norm);
        return mapped != null ? mapped : gameName;
    }
    
    public Map<String, Game> getGames() {
        return new HashMap<>(games);
    }
    
    public List<String> getStrategyNames() {
        return new ArrayList<>(strategyNames);
    }
    
    public int getDefaultRounds() {
        return defaultRounds;
    }
}
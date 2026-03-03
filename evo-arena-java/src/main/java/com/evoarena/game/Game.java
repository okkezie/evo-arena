package com.evoarena.game;

import com.evoarena.config.GameConfig;

import java.util.*;

/**
 * Game class for game theory simulations.
 * Config-driven via fromConfig factory method; supports any 2x2 game with custom actions/labels.
 */
public class Game {
    private final Map<Tuple2<String, String>, Tuple2<Integer, Integer>> payoffs;
    private final List<String> validActions;
    private final String description;

    public Game(Map<Tuple2<String, String>, Tuple2<Integer, Integer>> payoffs, 
                List<String> validActions, String description) {
        this.payoffs = new HashMap<>(payoffs);
        this.validActions = new ArrayList<>(validActions);
        this.description = description != null ? description : "";
    }

    public void validateMove(String move) {
        if (!validActions.contains(move)) {
            throw new IllegalArgumentException(
                "Invalid move: " + move + ". Valid actions: " + validActions);
        }
    }

    public Tuple2<Integer, Integer> getPayoff(String p1Move, String p2Move) {
        validateMove(p1Move);
        validateMove(p2Move);
        Tuple2<String, String> key = new Tuple2<>(p1Move, p2Move);
        Tuple2<Integer, Integer> payoff = payoffs.get(key);
        if (payoff == null) {
            throw new IllegalArgumentException("No payoff defined for moves: " + p1Move + ", " + p2Move);
        }
        return payoff;
    }

    public static Game fromConfig(GameConfig config) {
        Map<Tuple2<String, String>, Tuple2<Integer, Integer>> payoffs = new HashMap<>();
        
        for (Map.Entry<String, List<Integer>> entry : config.getPayoffs().entrySet()) {
            String keyStr = entry.getKey();
            List<Integer> value = entry.getValue();
            
            // Parse string representation of tuple like "('C', 'C')"
            Tuple2<String, String> moves = parseTupleKey(keyStr);
            payoffs.put(moves, new Tuple2<>(value.get(0), value.get(1)));
        }
        
        String desc = config.getDescription() != null ? config.getDescription() 
            : (config.getName() != null ? config.getName() : "Game") + " payoff matrix.";
        
        return new Game(payoffs, config.getValidActions(), desc);
    }

    private static Tuple2<String, String> parseTupleKey(String keyStr) {
        // Parse string like "('C', 'C')" or "(C, C)"
        String trimmed = keyStr.trim();
        if (trimmed.startsWith("(") && trimmed.endsWith(")")) {
            trimmed = trimmed.substring(1, trimmed.length() - 1);
        }
        
        String[] parts = trimmed.split(",");
        if (parts.length != 2) {
            throw new IllegalArgumentException("Invalid tuple format: " + keyStr);
        }
        
        String first = parts[0].trim().replace("'", "").replace("\"", "");
        String second = parts[1].trim().replace("'", "").replace("\"", "");
        
        return new Tuple2<>(first, second);
    }

    public List<String> getValidActions() {
        return new ArrayList<>(validActions);
    }

    public String getDescription() {
        return description;
    }

    public Map<Tuple2<String, String>, Tuple2<Integer, Integer>> getPayoffs() {
        return new HashMap<>(payoffs);
    }
}
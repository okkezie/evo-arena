package com.evoarena.strategy;

import java.util.List;

/**
 * Cooperates first, then copies opponent's last move.
 * Classic forgiving strategy.
 */
public class TitForTat extends Strategy {
    @Override
    public String decide(List<String> opponentHistory) {
        if (opponentHistory == null || opponentHistory.isEmpty()) {
            return "C";  // Start with cooperate
        }
        return opponentHistory.get(opponentHistory.size() - 1);  // Mirror last move
    }
}
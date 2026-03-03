package com.evoarena.strategy;

import java.util.List;

/**
 * Cooperates until opponent defects once, then always defects.
 * Punitive strategy.
 */
public class GrimTrigger extends Strategy {
    @Override
    public String decide(List<String> opponentHistory) {
        if (opponentHistory != null && opponentHistory.contains("D")) {
            return "D";  // Permanent punishment
        }
        return "C";
    }
}
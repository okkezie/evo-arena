package com.evoarena.strategy;

import java.util.List;

/**
 * Forgiving variant of TitForTat: cooperates after 2 consecutive defects.
 * Demonstrates custom strategy.
 */
public class ForgivingTitForTat extends Strategy {
    /**
     * Start C, mirror last, but forgive after two D's (encourages recovery).
     */
    @Override
    public String decide(List<String> opponentHistory) {
        if (opponentHistory == null || opponentHistory.isEmpty()) {
            return "C";
        }
        if (opponentHistory.size() >= 2) {
            String last = opponentHistory.get(opponentHistory.size() - 1);
            String secondLast = opponentHistory.get(opponentHistory.size() - 2);
            if ("D".equals(last) && "D".equals(secondLast)) {
                return "C";  // forgive double defect
            }
        }
        return opponentHistory.get(opponentHistory.size() - 1);  // else mirror
    }
}
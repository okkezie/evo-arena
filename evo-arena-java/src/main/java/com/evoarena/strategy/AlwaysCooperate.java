package com.evoarena.strategy;

import java.util.List;

/**
 * Always cooperates, regardless of history.
 */
public class AlwaysCooperate extends Strategy {
    @Override
    public String decide(List<String> opponentHistory) {
        return "C";
    }
}
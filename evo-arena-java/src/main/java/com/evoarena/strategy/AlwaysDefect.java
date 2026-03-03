package com.evoarena.strategy;

import java.util.List;

/**
 * Always defects, regardless of history.
 */
public class AlwaysDefect extends Strategy {
    @Override
    public String decide(List<String> opponentHistory) {
        return "D";
    }
}
package com.evoarena.strategy;

import java.util.List;
import java.util.Random;

/**
 * Chooses randomly between 'C' and 'D' every move.
 */
public class RandomMove extends Strategy {
    private final Random random;

    public RandomMove() {
        this.random = new Random();
    }

    public RandomMove(long seed) {
        this.random = new Random(seed);
    }

    @Override
    public String decide(List<String> opponentHistory) {
        return random.nextBoolean() ? "C" : "D";
    }
}
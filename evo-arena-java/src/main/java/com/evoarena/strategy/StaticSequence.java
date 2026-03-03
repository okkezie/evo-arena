package com.evoarena.strategy;

import java.util.List;

/**
 * Plays a fixed sequence of moves provided at initialization.
 * If rounds exceed sequence length, it raises an error.
 */
public class StaticSequence extends Strategy {
    private final List<String> sequence;
    private int currentRound;

    public StaticSequence(List<String> sequence) {
        this.sequence = sequence;
        this.currentRound = 0;
    }

    @Override
    public String decide(List<String> opponentHistory) {
        if (currentRound >= sequence.size()) {
            throw new IllegalStateException("Static sequence exhausted (rounds > sequence length)");
        }
        String move = sequence.get(currentRound);
        currentRound++;
        return move;
    }

    public void reset() {
        currentRound = 0;
    }
}
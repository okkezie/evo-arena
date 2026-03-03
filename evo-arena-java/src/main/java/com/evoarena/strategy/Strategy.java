package com.evoarena.strategy;

import java.util.List;

/**
 * Base abstract class for game strategies.
 * Subclasses implement decide() based on opponent's history.
 * All strategies loaded dynamically from system/ and custom/.
 */
public abstract class Strategy {
    /**
     * Decide next move based on opponent's move history (abstract 'C'/'D').
     * @param opponentHistory List of opponent's past moves
     * @return 'C' (coop-like) or 'D' (defect-like) for semantic compatibility
     */
    public abstract String decide(List<String> opponentHistory);
}
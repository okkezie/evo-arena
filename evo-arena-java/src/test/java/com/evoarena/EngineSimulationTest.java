package com.evoarena;

import com.evoarena.engine.GameTheoryEngine;
import com.evoarena.game.Tuple2;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

public class EngineSimulationTest {
    @Test
    void testBasicSimulationReturnsScores() throws Exception {
        GameTheoryEngine engine = new GameTheoryEngine();
        Map<String, Object> result = engine.playGame("PD", 0, "AlwaysCooperate", "AlwaysDefect", 5, null, null, null, null, null, null, null);

        assertNotNull(result.get("scores"));
        assertTrue(result.get("scores") instanceof Tuple2);
        Tuple2<?, ?> scores = (Tuple2<?, ?>) result.get("scores");
        assertNotNull(scores.getFirst());
        assertNotNull(scores.getSecond());
    }

    @Test
    void testTournamentRankingNotEmpty() throws Exception {
        GameTheoryEngine engine = new GameTheoryEngine();
        Map<String, Object> result = engine.roundRobinTournament("PD", 3, 1, 0.0);

        assertTrue(result.containsKey("ranking"));
        Object ranking = result.get("ranking");
        assertTrue(ranking instanceof java.util.List);
        assertFalse(((java.util.List<?>) ranking).isEmpty());
    }
}
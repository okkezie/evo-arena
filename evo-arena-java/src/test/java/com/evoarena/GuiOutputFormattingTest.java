package com.evoarena;

import com.evoarena.game.Tuple2;
import com.evoarena.gui.EvoArenaGUI;
import org.junit.jupiter.api.Test;

import java.awt.GraphicsEnvironment;
import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.assumeFalse;

public class GuiOutputFormattingTest {
    @Test
    void testFormatBasicOutputUsesScoresTuple() throws Exception {
        assumeFalse(GraphicsEnvironment.isHeadless());
        EvoArenaGUI gui = new EvoArenaGUI();

        Method formatter = EvoArenaGUI.class.getDeclaredMethod("formatBasicOutput", Map.class, int.class, String.class, String.class);
        formatter.setAccessible(true);

        Map<String, Object> result = new HashMap<>();
        result.put("scores", new Tuple2<>(10, 3));

        try {
            String output = (String) formatter.invoke(gui, result, 0, "TitForTat", "AlwaysDefect");

            assertTrue(output.contains("TitForTat"));
            assertTrue(output.contains("AlwaysDefect"));
            assertTrue(output.contains("WINS"));
        } finally {
            gui.dispose();
        }
    }
}
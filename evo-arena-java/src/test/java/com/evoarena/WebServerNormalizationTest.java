package com.evoarena;

import org.junit.jupiter.api.Test;

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

public class WebServerNormalizationTest {
    @Test
    void testNormalizeListHandlesMapEntry() throws Exception {
        Class<?> handlerClass = Class.forName("com.evoarena.web.EvoArenaWebServer$EvoArenaHandler");
        Constructor<?> ctor = handlerClass.getDeclaredConstructor();
        ctor.setAccessible(true);
        Object handler = ctor.newInstance();

        Method normalizeList = handlerClass.getDeclaredMethod("normalizeList", List.class);
        normalizeList.setAccessible(true);

        List<Map.Entry<String, Double>> ranking = new ArrayList<>();
        ranking.add(Map.entry("TitForTat", 42.0));

        @SuppressWarnings("unchecked")
        List<Object> normalized = (List<Object>) normalizeList.invoke(handler, ranking);

        assertEquals(1, normalized.size());
        assertTrue(normalized.get(0) instanceof Map);
        @SuppressWarnings("unchecked")
        Map<String, Object> entryMap = (Map<String, Object>) normalized.get(0);
        assertEquals("TitForTat", entryMap.get("key"));
        assertEquals(42.0, (Double) entryMap.get("value"));
    }
}
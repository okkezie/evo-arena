package com.evoarena.strategy.registry;

import com.evoarena.strategy.*;
import java.util.*;

/**
 * Registry for all available strategies.
 * Provides factory methods for creating strategy instances.
 */
public class StrategyRegistry {
    
    private static final Map<String, Class<? extends Strategy>> STRATEGIES = new HashMap<>();
    
    static {
        // Register all built-in strategies
        register("AlwaysCooperate", AlwaysCooperate.class);
        register("AlwaysDefect", AlwaysDefect.class);
        register("TitForTat", TitForTat.class);
        register("GrimTrigger", GrimTrigger.class);
        register("RandomMove", RandomMove.class);
        register("ForgivingTitForTat", ForgivingTitForTat.class);
        // StaticSequence is special - requires constructor args
        register("StaticSequence", StaticSequence.class);
    }
    
    private static void register(String name, Class<? extends Strategy> clazz) {
        STRATEGIES.put(name, clazz);
    }
    
    /**
     * Get a strategy instance by name.
     */
    public static Strategy getStrategy(String name) {
        Class<? extends Strategy> clazz = STRATEGIES.get(name);
        if (clazz == null) {
            throw new IllegalArgumentException("Unknown strategy: " + name + 
                ". Available: " + getAvailableStrategies());
        }
        
        try {
            return clazz.getDeclaredConstructor().newInstance();
        } catch (Exception e) {
            throw new IllegalArgumentException("Cannot instantiate strategy: " + name + 
                ". Note: StaticSequence requires a sequence parameter.", e);
        }
    }
    
    /**
     * Create a StaticSequence strategy with the given sequence.
     */
    public static StaticSequence createStaticSequence(List<String> sequence) {
        return new StaticSequence(sequence);
    }
    
    /**
     * Check if a strategy name is registered.
     */
    public static boolean hasStrategy(String name) {
        return STRATEGIES.containsKey(name);
    }
    
    /**
     * Get all available strategy names.
     */
    public static List<String> getAvailableStrategies() {
        List<String> names = new ArrayList<>(STRATEGIES.keySet());
        Collections.sort(names);
        return names;
    }
}
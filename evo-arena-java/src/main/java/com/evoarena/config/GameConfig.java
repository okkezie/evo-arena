package com.evoarena.config;

import java.util.List;
import java.util.Map;

/**
 * Configuration class for a game, used for JSON/YAML deserialization.
 */
public class GameConfig {
    private String name;
    private Map<String, List<Integer>> payoffs;
    private List<String> validActions;
    private String description;

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public Map<String, List<Integer>> getPayoffs() {
        return payoffs;
    }

    public void setPayoffs(Map<String, List<Integer>> payoffs) {
        this.payoffs = payoffs;
    }

    public List<String> getValidActions() {
        return validActions;
    }

    public void setValidActions(List<String> validActions) {
        this.validActions = validActions;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
    }
}
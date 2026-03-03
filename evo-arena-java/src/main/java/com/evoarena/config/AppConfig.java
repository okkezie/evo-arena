package com.evoarena.config;

import java.util.Map;

/**
 * Root configuration class for the application.
 */
public class AppConfig {
    private Map<String, GameConfig> games;
    private int defaultRounds = 10;

    public Map<String, GameConfig> getGames() {
        return games;
    }

    public void setGames(Map<String, GameConfig> games) {
        this.games = games;
    }

    public int getDefaultRounds() {
        return defaultRounds;
    }

    public void setDefaultRounds(int defaultRounds) {
        this.defaultRounds = defaultRounds;
    }
}
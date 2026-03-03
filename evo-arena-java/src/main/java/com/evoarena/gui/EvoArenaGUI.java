package com.evoarena.gui;

import com.evoarena.engine.GameTheoryEngine;
import com.evoarena.game.Game;
import com.evoarena.game.Tuple2;
import com.evoarena.network.NetworkGameClient;
import com.evoarena.network.NetworkGameServer;
import com.evoarena.strategy.Strategy;

import javax.swing.*;
import javax.swing.border.*;
import java.awt.*;
import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.HashMap;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.BiFunction;

import org.jfree.chart.ChartFactory;
import org.jfree.chart.JFreeChart;
import org.jfree.chart.plot.PlotOrientation;
import org.jfree.data.category.DefaultCategoryDataset;
import org.jfree.data.general.DefaultPieDataset;
import org.jfree.data.xy.XYSeries;
import org.jfree.data.xy.XYSeriesCollection;

/**
 * Graphical User Interface for EvoArena game theory simulator.
 * Provides interactive controls for game selection, simulation configuration, and results visualization.
 */
public class EvoArenaGUI extends JFrame {

    private GameTheoryEngine engine;
    private JTextArea outputText;
    private ChartPanel chartPanel;
    private JComboBox<String> gameCombo;
    private JComboBox<String> simTypeCombo;
    private JPanel paramsPanel;
    private JLabel statusLabel;
    private JLabel gameDescLabel;
    private final Map<String, JComponent> paramWidgets = new HashMap<>();
    
    public EvoArenaGUI() {
        super("EvoArena - Game Theory Simulator");
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setSize(900, 700);
        setLocationRelativeTo(null);
        
        // Initialize engine
        try {
            engine = new GameTheoryEngine();
        } catch (IOException e) {
            JOptionPane.showMessageDialog(this, 
                "Failed to initialize engine: " + e.getMessage(), 
                "Error", JOptionPane.ERROR_MESSAGE);
            engine = null;
        }
        
        initComponents();
    }
    
    private void initComponents() {
        setLayout(new BorderLayout(10, 10));
        
        // Title
        JLabel titleLabel = new JLabel("EvoArena: Game Theory Simulator", JLabel.CENTER);
        titleLabel.setFont(new Font("Arial", Font.BOLD, 20));
        titleLabel.setBorder(new EmptyBorder(10, 10, 10, 10));
        add(titleLabel, BorderLayout.NORTH);
        
        // Main content panel
        JPanel contentPanel = new JPanel(new BorderLayout(10, 10));
        contentPanel.setBorder(new EmptyBorder(10, 10, 10, 10));
        
        // Configuration panel
        JPanel configPanel = createConfigPanel();
        contentPanel.add(configPanel, BorderLayout.WEST);
        
        // Output panel
        JPanel outputPanel = createOutputPanel();
        contentPanel.add(outputPanel, BorderLayout.CENTER);
        
        add(contentPanel, BorderLayout.CENTER);
        
        // Status bar
        statusLabel = new JLabel("Ready");
        statusLabel.setBorder(new BevelBorder(BevelBorder.LOWERED));
        add(statusLabel, BorderLayout.SOUTH);
    }
    
    private JPanel createConfigPanel() {
        JPanel panel = new JPanel();
        panel.setLayout(new BoxLayout(panel, BoxLayout.Y_AXIS));
        panel.setBorder(BorderFactory.createTitledBorder("Configuration"));
        panel.setPreferredSize(new Dimension(360, 0));
        
        // Game selection
        JPanel gamePanel = new JPanel(new FlowLayout(FlowLayout.LEFT));
        gamePanel.add(new JLabel("Game:"));
        if (engine != null) {
            gameCombo = new JComboBox<>(engine.getGames().keySet().toArray(new String[0]));
        } else {
            gameCombo = new JComboBox<>(new String[]{"PD"});
        }
        gameCombo.setPreferredSize(new Dimension(150, 25));
        gameCombo.addActionListener(e -> updateGameDescription());
        gamePanel.add(gameCombo);
        panel.add(gamePanel);
        
        // Game description
        gameDescLabel = new JLabel(" ");
        gameDescLabel.setFont(new Font("Arial", Font.ITALIC, 11));
        gameDescLabel.setForeground(Color.GRAY);
        JPanel descPanel = new JPanel(new FlowLayout(FlowLayout.LEFT));
        descPanel.add(gameDescLabel);
        panel.add(descPanel);
        updateGameDescription();
        
        // Simulation type
        JPanel simPanel = new JPanel(new FlowLayout(FlowLayout.LEFT));
        simPanel.add(new JLabel("Simulation Type:"));
        simTypeCombo = new JComboBox<>(new String[]{
            "0: Basic Game (Human/AI)",
            "1: Single Repeated Match",
            "2: Round-Robin Tournament",
            "3: Evolution Simulation",
            "4: Network Game"
        });
        simTypeCombo.setPreferredSize(new Dimension(210, 25));
        simTypeCombo.addActionListener(e -> updateParamsPanel());
        simPanel.add(simTypeCombo);
        panel.add(simPanel);
        
        // Parameters panel
        paramsPanel = new JPanel();
        paramsPanel.setBorder(BorderFactory.createTitledBorder("Parameters"));
        paramsPanel.setLayout(new BoxLayout(paramsPanel, BoxLayout.Y_AXIS));
        panel.add(paramsPanel);
        
        updateParamsPanel();
        
        // Buttons
        JPanel buttonPanel = new JPanel(new FlowLayout(FlowLayout.CENTER));
        JButton startButton = new JButton("Start Simulation");
        startButton.addActionListener(e -> startSimulation());
        buttonPanel.add(startButton);
        
        JButton clearButton = new JButton("Clear Output");
        clearButton.addActionListener(e -> outputText.setText(""));
        buttonPanel.add(clearButton);
        
        panel.add(buttonPanel);
        
        return panel;
    }
    
    private JPanel createOutputPanel() {
        JPanel panel = new JPanel(new BorderLayout());
        panel.setBorder(BorderFactory.createTitledBorder("Output & Results"));
        
        JSplitPane splitPane = new JSplitPane(JSplitPane.VERTICAL_SPLIT);
        splitPane.setResizeWeight(0.6);

        outputText = new JTextArea(12, 50);
        outputText.setFont(new Font("Monospaced", Font.PLAIN, 12));
        outputText.setEditable(false);
        JScrollPane scrollPane = new JScrollPane(outputText);

        chartPanel = new ChartPanel();
        splitPane.setTopComponent(scrollPane);
        splitPane.setBottomComponent(chartPanel);
        panel.add(splitPane, BorderLayout.CENTER);
        
        return panel;
    }
    
    private void updateGameDescription() {
        if (engine == null) return;
        String gameName = (String) gameCombo.getSelectedItem();
        Game game = engine.getGames().get(gameName);
        if (game != null) {
            gameDescLabel.setText("Description: " + game.getDescription());
        }
    }
    
    private void updateParamsPanel() {
        paramsPanel.removeAll();
        paramWidgets.clear();

        int simType = simTypeCombo.getSelectedIndex();

        if (simType == 0) {
            addParamRow("mode", "Mode (0=Auto, 1=Human vs AI, 2=Human vs Human):",
                new JSpinner(new SpinnerNumberModel(0, 0, 2, 1)));
            if (engine != null) {
                JComboBox<String> strat1 = new JComboBox<>(engine.getStrategyNames().toArray(new String[0]));
                JComboBox<String> strat2 = new JComboBox<>(engine.getStrategyNames().toArray(new String[0]));
                strat1.addActionListener(e -> updateParamsPanel());
                strat2.addActionListener(e -> updateParamsPanel());
                addParamRow("strat1", "Strategy 1:", strat1);
                addParamRow("strat2", "Strategy 2:", strat2);
                if ("StaticSequence".equals(strat1.getSelectedItem())) {
                    addParamRow("strat1_sequence", "Strategy 1 Sequence:", new JTextField(18));
                }
                if ("StaticSequence".equals(strat2.getSelectedItem())) {
                    addParamRow("strat2_sequence", "Strategy 2 Sequence:", new JTextField(18));
                }
            }
            addParamRow("rounds", "Rounds:",
                new JSpinner(new SpinnerNumberModel(10, 1, 1000, 1)));
        } else if (simType == 1) {
            if (engine != null) {
                addParamRow("strat1", "Strategy 1:",
                    new JComboBox<>(engine.getStrategyNames().toArray(new String[0])));
                addParamRow("strat2", "Strategy 2:",
                    new JComboBox<>(engine.getStrategyNames().toArray(new String[0])));
            }
            addParamRow("rounds", "Rounds:",
                new JSpinner(new SpinnerNumberModel(100, 1, 10000, 1)));
            addParamRow("noise", "Noise (0-0.2):",
                new JSpinner(new SpinnerNumberModel(0.0, 0.0, 0.2, 0.01)));
        } else if (simType == 2) {
            addParamRow("rounds_per_match", "Rounds per Match:",
                new JSpinner(new SpinnerNumberModel(100, 1, 10000, 1)));
            addParamRow("repeats", "Repeats:",
                new JSpinner(new SpinnerNumberModel(1, 1, 100, 1)));
            addParamRow("noise", "Noise (0-0.2):",
                new JSpinner(new SpinnerNumberModel(0.0, 0.0, 0.2, 0.01)));
        } else if (simType == 3) {
            addParamRow("pop_size", "Population Size:",
                new JSpinner(new SpinnerNumberModel(100, 10, 500, 10)));
            addParamRow("generations", "Generations:",
                new JSpinner(new SpinnerNumberModel(30, 1, 500, 1)));
            addParamRow("rounds_per_match", "Rounds per Match:",
                new JSpinner(new SpinnerNumberModel(100, 1, 10000, 1)));
            addParamRow("noise", "Noise (0-0.2):",
                new JSpinner(new SpinnerNumberModel(0.0, 0.0, 0.2, 0.01)));
        } else if (simType == 4) {
            addParamRow("net_role", "Role (Host/Join):",
                new JComboBox<>(new String[]{"Host", "Join"}));
            addParamRow("net_player_type", "Player Type (Human/AI):",
                new JComboBox<>(new String[]{"Human", "AI"}));
            if (engine != null) {
                addParamRow("net_strategy", "Strategy (AI only):",
                    new JComboBox<>(engine.getStrategyNames().toArray(new String[0])));
            }
            addParamRow("net_sequence", "StaticSequence (comma-separated):",
                new JTextField(18));
            addParamRow("net_rounds", "Rounds (host only):",
                new JSpinner(new SpinnerNumberModel(10, 1, 1000, 1)));
            addParamRow("net_host", "Host Address:",
                new JTextField("127.0.0.1", 18));
            addParamRow("net_port", "Port (0=auto):",
                new JSpinner(new SpinnerNumberModel(0, 0, 65535, 1)));
        }

        paramsPanel.revalidate();
        paramsPanel.repaint();
    }

    private void addParamRow(String key, String label, JComponent component) {
        JPanel row = new JPanel(new FlowLayout(FlowLayout.LEFT));
        row.add(new JLabel(label));
        row.add(component);
        paramsPanel.add(row);
        paramWidgets.put(key, component);
    }

    private void appendOutput(String message) {
        SwingUtilities.invokeLater(() -> outputText.append(message + "\n"));
    }

    // Human-readable output formatting methods
    private String formatBasicOutput(java.util.Map<String, Object> result, int mode, String strat1, String strat2) {
        StringBuilder sb = new StringBuilder();
        sb.append("\n=== MATCH RESULT ===\n");
        
        Tuple2<Integer, Integer> scoresTuple = (Tuple2<Integer, Integer>) result.get("scores");
        Integer p1Score = scoresTuple != null ? scoresTuple.getFirst() : ((Number) result.get("p1_score")).intValue();
        Integer p2Score = scoresTuple != null ? scoresTuple.getSecond() : ((Number) result.get("p2_score")).intValue();
        
        sb.append(String.format("%-15s: %d\n", strat1 + " (P1)", p1Score));
        sb.append(String.format("%-15s: %d\n", strat2 + " (P2)", p2Score));
        sb.append("\n");
        
        if (p1Score > p2Score) {
            if (mode == 1) {
                sb.append("🎉 YOU WON against the AI!\n");
            } else if (mode == 2) {
                sb.append("🏆 Player One WINS!\n");
            } else {
                sb.append("🏆 " + strat1 + " WINS against " + strat2 + "!\n");
            }
        } else if (p2Score > p1Score) {
            if (mode == 1) {
                sb.append("😔 You LOST to the AI.\n");
            } else if (mode == 2) {
                sb.append("🏆 Player Two WINS!\n");
            } else {
                sb.append("🏆 " + strat2 + " WINS against " + strat1 + "!\n");
            }
        } else {
            sb.append("🤝 It's a DRAW!\n");
        }
        
        return sb.toString();
    }

    private String formatRepeatedOutput(java.util.Map<String, Object> result, String strat1, String strat2) {
        StringBuilder sb = new StringBuilder();
        sb.append("\n=== REPEATED MATCH RESULT ===\n");
        
        @SuppressWarnings("unchecked")
        java.util.Map<String, Double> totals = (java.util.Map<String, Double>) result.get("totalScores");
        Double p1Total = totals != null ? totals.get(strat1) : null;
        Double p2Total = totals != null ? totals.get(strat2) : null;
        if (p1Total == null || p2Total == null) {
            @SuppressWarnings("unchecked")
            Tuple2<Integer, Integer> scores = (Tuple2<Integer, Integer>) result.get("scores");
            if (scores != null) {
                p1Total = scores.getFirst().doubleValue();
                p2Total = scores.getSecond().doubleValue();
            }
        }
        
        sb.append(String.format("%-20s: %.1f\n", strat1, p1Total != null ? p1Total : 0.0));
        sb.append(String.format("%-20s: %.1f\n", strat2, p2Total != null ? p2Total : 0.0));
        sb.append("\n");
        
        if (p1Total > p2Total) {
            sb.append("🏆 " + strat1 + " WINS!\n");
        } else if (p2Total > p1Total) {
            sb.append("🏆 " + strat2 + " WINS!\n");
        } else {
            sb.append("🤝 It's a DRAW!\n");
        }
        
        return sb.toString();
    }

    private String formatTournamentOutput(java.util.Map<String, Object> result) {
        StringBuilder sb = new StringBuilder();
        sb.append("\n=== TOURNAMENT LEADERBOARD ===\n");
        
        @SuppressWarnings("unchecked")
        java.util.List<java.util.Map<String, Object>> ranking = (java.util.List<java.util.Map<String, Object>>) result.get("ranking");
        
        sb.append(String.format("%-4s %-20s %10s\n", "Rank", "Strategy", "Score"));
        sb.append("-".repeat(40)).append("\n");
        
        int rank = 1;
        for (java.util.Map<String, Object> entry : ranking) {
            String name = entry.get("key").toString();
            Double score = ((Number) entry.get("value")).doubleValue();
            sb.append(String.format("%-4d %-20s %10.1f\n", rank++, name, score));
        }
        
        if (!ranking.isEmpty()) {
            String winner = ranking.get(0).get("key").toString();
            sb.append("\n🏆 WINNER: ").append(winner).append("!\n");
        }
        
        return sb.toString();
    }

    private String formatEvolutionOutput(java.util.Map<String, Object> result) {
        StringBuilder sb = new StringBuilder();
        sb.append("\n=== EVOLUTION RESULTS ===\n");
        
        @SuppressWarnings("unchecked")
        java.util.List<java.util.Map<String, Object>> ranking = (java.util.List<java.util.Map<String, Object>>) result.get("final_ranking");
        
        sb.append("Final Strategy Frequencies:\n");
        sb.append(String.format("%-4s %-20s %10s\n", "Rank", "Strategy", "Frequency"));
        sb.append("-".repeat(40)).append("\n");
        
        int rank = 1;
        for (java.util.Map<String, Object> entry : ranking) {
            String name = entry.get("key").toString();
            Double freq = ((Number) entry.get("value")).doubleValue();
            sb.append(String.format("%-4d %-20s %9.1f%%\n", rank++, name, freq * 100));
        }
        
        if (!ranking.isEmpty()) {
            String winner = ranking.get(0).get("key").toString();
            sb.append("\n🏆 DOMINANT STRATEGY: ").append(winner).append("!\n");
        }
        
        return sb.toString();
    }

    private int getIntParam(String key, int fallback) {
        JComponent comp = paramWidgets.get(key);
        if (comp instanceof JSpinner) {
            Object value = ((JSpinner) comp).getValue();
            if (value instanceof Number) {
                return ((Number) value).intValue();
            }
        } else if (comp instanceof JTextField) {
            try {
                return Integer.parseInt(((JTextField) comp).getText().trim());
            } catch (NumberFormatException ignored) {
            }
        } else if (comp instanceof JComboBox) {
            try {
                return Integer.parseInt(((JComboBox<?>) comp).getSelectedItem().toString());
            } catch (Exception ignored) {
            }
        }
        return fallback;
    }

    private double getDoubleParam(String key, double fallback) {
        JComponent comp = paramWidgets.get(key);
        if (comp instanceof JSpinner) {
            Object value = ((JSpinner) comp).getValue();
            if (value instanceof Number) {
                return ((Number) value).doubleValue();
            }
        }
        return fallback;
    }

    private String getStringParam(String key, String fallback) {
        JComponent comp = paramWidgets.get(key);
        if (comp instanceof JTextField) {
            String value = ((JTextField) comp).getText().trim();
            return value.isEmpty() ? fallback : value;
        } else if (comp instanceof JComboBox) {
            Object value = ((JComboBox<?>) comp).getSelectedItem();
            return value != null ? value.toString() : fallback;
        }
        return fallback;
    }

    private String getHumanMoveDialog(Game game, String playerLabel) {
        AtomicReference<String> choice = new AtomicReference<>();
        Runnable dialogTask = () -> {
            Object selection = JOptionPane.showInputDialog(
                this,
                "Choose move for " + playerLabel + ":",
                "Move Selection",
                JOptionPane.QUESTION_MESSAGE,
                null,
                game.getValidActions().toArray(new String[0]),
                game.getValidActions().get(0)
            );
            if (selection != null) {
                choice.set(selection.toString());
            }
        };
        try {
            if (SwingUtilities.isEventDispatchThread()) {
                dialogTask.run();
            } else {
                SwingUtilities.invokeAndWait(dialogTask);
            }
        } catch (Exception e) {
            appendOutput("Error getting move: " + e.getMessage());
        }
        return choice.get();
    }

    private List<String> parseSequence(Game game, String raw, int rounds) {
        if (raw == null || raw.trim().isEmpty()) {
            return null;
        }
        String[] parts = raw.split(",");
        List<String> abstractMoves = new ArrayList<>();
        List<String> valid = game.getValidActions();
        for (String part : parts) {
            String trimmed = part.trim();
            if (trimmed.isEmpty()) {
                continue;
            }
            String lower = trimmed.toLowerCase();
            String concrete;
            if (valid.stream().anyMatch(v -> v.equalsIgnoreCase(trimmed))) {
                concrete = valid.stream().filter(v -> v.equalsIgnoreCase(trimmed)).findFirst().orElse(valid.get(0));
            } else if ("c".equals(lower) || "d".equals(lower)) {
                concrete = engine.abstractToConcrete(game, trimmed.toUpperCase());
            } else {
                JOptionPane.showMessageDialog(this,
                    "Invalid move in sequence: " + trimmed + "\nValid: " + valid,
                    "StaticSequence Error",
                    JOptionPane.ERROR_MESSAGE);
                return null;
            }
            abstractMoves.add(engine.concreteToAbstract(game, concrete));
        }
        if (rounds > 0 && abstractMoves.size() != rounds) {
            JOptionPane.showMessageDialog(this,
                "Sequence must contain exactly " + rounds + " moves.",
                "StaticSequence Error",
                JOptionPane.ERROR_MESSAGE);
            return null;
        }
        return abstractMoves;
    }

    private void startSimulation() {
        if (engine == null) {
            JOptionPane.showMessageDialog(this, "Engine not initialized", "Error", JOptionPane.ERROR_MESSAGE);
            return;
        }

        String gameName = (String) gameCombo.getSelectedItem();
        int simType = simTypeCombo.getSelectedIndex();

        outputText.append("=== Starting Simulation ===\n");
        outputText.append("Game: " + gameName + "\n");
        statusLabel.setText("Simulation running...");

        new Thread(() -> {
            try {
                if (simType == 0) {
                    int mode = getIntParam("mode", 0);
                    String strat1 = getStringParam("strat1", null);
                    String strat2 = getStringParam("strat2", null);
                    int rounds = getIntParam("rounds", engine.getDefaultRounds());
                    Game game = engine.getGames().get(gameName);

                    Map<String, Object> strat1Args = null;
                    Map<String, Object> strat2Args = null;

                    if ("StaticSequence".equals(strat1)) {
                        String raw = getStringParam("strat1_sequence", "");
                        List<String> sequence = parseSequence(game, raw, rounds);
                        if (sequence == null) {
                            return;
                        }
                        strat1Args = new HashMap<>();
                        strat1Args.put("sequence", sequence);
                    }

                    if ("StaticSequence".equals(strat2)) {
                        String raw = getStringParam("strat2_sequence", "");
                        List<String> sequence = parseSequence(game, raw, rounds);
                        if (sequence == null) {
                            return;
                        }
                        strat2Args = new HashMap<>();
                        strat2Args.put("sequence", sequence);
                    }

                    BiFunction<Game, String, String> p1Input = (g, label) -> getHumanMoveDialog(g, "P1");
                    BiFunction<Game, String, String> p2Input = (g, label) -> getHumanMoveDialog(g, "P2");

                    appendOutput("Running basic game (mode=" + mode + ")...");
                    List<Tuple2<Integer, Integer>> scoreHistory = new ArrayList<>();
                    java.util.concurrent.atomic.AtomicReference<Map<String, Object>> finalResult = new java.util.concurrent.atomic.AtomicReference<>();
                    engine.playGame(
                        gameName,
                        mode,
                        strat1,
                        strat2,
                        rounds,
                        p1Input,
                        p2Input,
                        roundResult -> {
                            appendOutput("Round " + roundResult.get("round") +
                                ": P1=" + roundResult.get("p1_move") +
                                ", P2=" + roundResult.get("p2_move") +
                                " | Scores=" + roundResult.get("scores"));
                            Object scores = roundResult.get("scores");
                            if (scores instanceof Tuple2<?, ?> tuple) {
                                scoreHistory.add(new Tuple2<>((Integer) tuple.getFirst(), (Integer) tuple.getSecond()));
                            } else if (scores instanceof List<?> list && list.size() == 2) {
                                scoreHistory.add(new Tuple2<>(((Number) list.get(0)).intValue(), ((Number) list.get(1)).intValue()));
                            }
                            SwingUtilities.invokeLater(() -> updateChartWithHistory(new ArrayList<>(scoreHistory)));
                            finalResult.set(roundResult);
                        },
                        strat1Args,
                        strat2Args,
                        null,
                        null
                    );
                    // Display human-readable summary
                    if (finalResult.get() != null) {
                        Map<String, Object> summary = new HashMap<>(finalResult.get());
                        summary.put("scores", summary.get("scores"));
                        appendOutput(formatBasicOutput(summary, mode, strat1, strat2));
                    }
                } else if (simType == 1) {
                    String strat1 = getStringParam("strat1", "TitForTat");
                    String strat2 = getStringParam("strat2", "AlwaysDefect");
                    int rounds = getIntParam("rounds", 100);
                    double noise = getDoubleParam("noise", 0.0);
                    appendOutput("Running repeated match...");
                    Map<String, Object> result = engine.repeatedMatch(gameName, strat1, strat2, rounds, noise);
                    appendOutput(formatRepeatedOutput(result, strat1, strat2));
                    updateChart(result);
                } else if (simType == 2) {
                    int roundsPerMatch = getIntParam("rounds_per_match", 100);
                    int repeats = getIntParam("repeats", 1);
                    double noise = getDoubleParam("noise", 0.0);
                    appendOutput("Running tournament...");
                    Map<String, Object> result = engine.roundRobinTournament(gameName, roundsPerMatch, repeats, noise);
                    appendOutput(formatTournamentOutput(result));
                    updateChart(result);
                } else if (simType == 3) {
                    int popSize = getIntParam("pop_size", 100);
                    int generations = getIntParam("generations", 30);
                    int roundsPerMatch = getIntParam("rounds_per_match", 100);
                    double noise = getDoubleParam("noise", 0.0);
                    appendOutput("Running evolution simulation...");
                    Map<String, Object> result = engine.evolutionarySimulation(gameName, popSize, generations, roundsPerMatch, noise);
                    appendOutput(formatEvolutionOutput(result));
                    updateEvolutionChart(result);
                } else if (simType == 4) {
                    runNetworkGame(gameName);
                }

                SwingUtilities.invokeLater(() -> statusLabel.setText("Simulation complete"));
            } catch (Exception e) {
                appendOutput("Error: " + e.getMessage());
                SwingUtilities.invokeLater(() -> statusLabel.setText("Error"));
            }
        }).start();
    }

    private void runNetworkGame(String gameName) {
        String role = getStringParam("net_role", "Host");
        String playerType = getStringParam("net_player_type", "Human");
        String stratName = getStringParam("net_strategy", null);
        String rawSequence = getStringParam("net_sequence", "");
        String host = getStringParam("net_host", "127.0.0.1");
        int port = getIntParam("net_port", 0);
        int rounds = getIntParam("net_rounds", engine.getDefaultRounds());
        boolean isAi = "AI".equalsIgnoreCase(playerType);

        if (role.equalsIgnoreCase("Host")) {
            runNetworkServer(gameName, host, port, rounds, isAi, stratName, rawSequence);
        } else {
            runNetworkClient(host, port, isAi, stratName, rawSequence);
        }
    }

    private void runNetworkServer(String gameName, String host, int port, int rounds,
                                  boolean isAi, String stratName, String rawSequence) {
        Game game = engine.getGames().get(gameName);
        List<String> sequence = null;
        Map<String, Object> stratArgs = new HashMap<>();
        if (isAi && "StaticSequence".equals(stratName)) {
            sequence = parseSequence(game, rawSequence, rounds);
            if (sequence == null) {
                return;
            }
            stratArgs.put("sequence", sequence);
        }

        try {
            NetworkGameServer server = new NetworkGameServer(host, port);
            server.start();
            appendOutput("=== Network Game: Server Mode ===");
            appendOutput("Host: " + server.getHost() + " Port: " + server.getPort());
            appendOutput("Session ID: " + server.getSessionId());
            server.waitForClient();
            appendOutput("Client connected. Performing handshake...");

            Map<String, Object> config = new HashMap<>();
            config.put("type", "CONFIG");
            config.put("game_name", gameName);
            config.put("rounds", rounds);
            config.put("strat1_name", stratName);
            config.put("strat1_args", stratArgs);
            config.put("server_player_type", isAi ? "AI" : "Human");
            config.put("available_strats", engine.getStrategyNames());
            config.put("valid_actions", game.getValidActions());
            server.sendMessage(config);

            Map<String, Object> ready = server.receiveMessage();
            if (ready == null || !"READY".equals(ready.get("type"))) {
                appendOutput("Client handshake failed.");
                server.close();
                return;
            }

            String clientPlayerType = String.valueOf(ready.getOrDefault("client_player_type", "Human"));
            String strat2Name = ready.get("strat2_name") != null ? ready.get("strat2_name").toString() : null;
            @SuppressWarnings("unchecked")
            Map<String, Object> strat2Args = (Map<String, Object>) ready.getOrDefault("strat2_args", new HashMap<>());

            Strategy strat1 = isAi && stratName != null ? engine.getStrategy(stratName, stratArgs) : null;
            List<String> p1History = new ArrayList<>();
            List<String> p2History = new ArrayList<>();

            int p1Score = 0;
            int p2Score = 0;

            appendOutput("Network game started.");
            for (int round = 1; round <= rounds; round++) {
                String p1Move;
                if (isAi && strat1 != null) {
                    String abstractMove = strat1.decide(p2History);
                    p1Move = engine.abstractToConcrete(game, abstractMove);
                } else {
                    p1Move = getHumanMoveDialog(game, "P1 (You) - Round " + round);
                }
                if (p1Move == null) {
                    break;
                }

                server.sendMessage(Map.of("type", "REQUEST_MOVE"));
                Map<String, Object> moveMsg = server.receiveMessage();
                if (moveMsg == null || !"MOVE".equals(moveMsg.get("type"))) {
                    appendOutput("Failed to get move from client.");
                    break;
                }
                String p2Move = moveMsg.get("move").toString();

                Tuple2<Integer, Integer> payoff = game.getPayoff(p1Move, p2Move);
                p1Score += payoff.getFirst();
                p2Score += payoff.getSecond();

                if (isAi && strat1 != null) {
                    p1History.add(engine.concreteToAbstract(game, p1Move));
                    p2History.add(engine.concreteToAbstract(game, p2Move));
                }

                Map<String, Object> result = new HashMap<>();
                result.put("round", round);
                result.put("p1_move", p1Move);
                result.put("p2_move", p2Move);
                result.put("payoff", payoff);
                result.put("scores", new Tuple2<>(p1Score, p2Score));

                server.sendMessage(Map.of("type", "ROUND_RESULT", "result", result));
                appendOutput("Round " + round + ": P1=" + p1Move + ", P2=" + p2Move +
                    " | Scores=(P1:" + p1Score + ", P2:" + p2Score + ")");
            }

            server.sendMessage(Map.of("type", "GAME_OVER", "scores", new Tuple2<>(p1Score, p2Score)));
            appendOutput("Game Over. Final Scores: P1=" + p1Score + ", P2=" + p2Score);
            server.close();
        } catch (Exception e) {
            appendOutput("Network server error: " + e.getMessage());
        }
    }

    private void runNetworkClient(String host, int port, boolean isAi, String stratName, String rawSequence) {
        try {
            if (port == 0) {
                appendOutput("Port is required when joining as client.");
                return;
            }

            NetworkGameClient client = new NetworkGameClient();
            client.connect(host, port);
            appendOutput("Connected. Waiting for server config...");

            Map<String, Object> config = client.receiveMessage();
            if (config == null || !"CONFIG".equals(config.get("type"))) {
                appendOutput("Invalid server handshake.");
                client.close();
                return;
            }

            String gameName = config.get("game_name").toString();
            int rounds = ((Number) config.get("rounds")).intValue();
            Game game = engine.getGames().get(gameName);
            @SuppressWarnings("unchecked")
            List<String> validActions = (List<String>) config.get("valid_actions");
            if (validActions != null && !validActions.isEmpty()) {
                // replace if server supplies
            }

            Map<String, Object> stratArgs = new HashMap<>();
            List<String> sequence = null;
            if (isAi && "StaticSequence".equals(stratName)) {
                sequence = parseSequence(game, rawSequence, rounds);
                if (sequence == null) {
                    client.close();
                    return;
                }
                stratArgs.put("sequence", sequence);
            }

            Map<String, Object> ready = new HashMap<>();
            ready.put("type", "READY");
            ready.put("strat2_name", stratName);
            ready.put("strat2_args", stratArgs);
            ready.put("client_player_type", isAi ? "AI" : "Human");
            client.sendMessage(ready);

            Strategy strat2 = isAi && stratName != null ? engine.getStrategy(stratName, stratArgs) : null;
            List<String> p1History = new ArrayList<>();
            List<String> p2History = new ArrayList<>();

            while (true) {
                Map<String, Object> msg = client.receiveMessage();
                if (msg == null) {
                    break;
                }
                String type = msg.get("type").toString();
                if ("REQUEST_MOVE".equals(type)) {
                    String move;
                    if (isAi && strat2 != null) {
                        String abstractMove = strat2.decide(p1History);
                        move = engine.abstractToConcrete(game, abstractMove);
                    } else {
                        move = getHumanMoveDialog(game, "P2 (You)");
                    }
                    client.sendMessage(Map.of("type", "MOVE", "move", move));
                } else if ("ROUND_RESULT".equals(type)) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> result = (Map<String, Object>) msg.get("result");
                    String p1Move = result.get("p1_move").toString();
                    String p2Move = result.get("p2_move").toString();
                    if (isAi && strat2 != null) {
                        p1History.add(engine.concreteToAbstract(game, p1Move));
                        p2History.add(engine.concreteToAbstract(game, p2Move));
                    }
                    appendOutput("Round " + result.get("round") + ": P1=" + p1Move + ", P2=" + p2Move +
                        " | Scores=" + result.get("scores"));
                } else if ("GAME_OVER".equals(type)) {
                    appendOutput("Game Over. Scores: " + msg.get("scores"));
                    break;
                } else if ("ERROR".equals(type)) {
                    appendOutput("Server error: " + msg.get("message"));
                    break;
                }
            }

            client.close();
        } catch (Exception e) {
            appendOutput("Network client error: " + e.getMessage());
        }
    }

    private void updateChart(Map<String, Object> result) {
        if (result == null || chartPanel == null) {
            return;
        }
        if (result.containsKey("scoreHistory")) {
            @SuppressWarnings("unchecked")
            List<Tuple2<Integer, Integer>> history = (List<Tuple2<Integer, Integer>>) result.get("scoreHistory");
            updateChartWithHistory(history);
        } else if (result.containsKey("scores")) {
            Object scores = result.get("scores");
            if (scores instanceof Tuple2<?, ?> tuple) {
                List<Tuple2<Integer, Integer>> history = List.of(new Tuple2<>((Integer) tuple.getFirst(), (Integer) tuple.getSecond()));
                updateChartWithHistory(history);
            }
        } else if (result.containsKey("totalScores")) {
            @SuppressWarnings("unchecked")
            Map<String, Double> totals = (Map<String, Double>) result.get("totalScores");
            updateChartWithTotals(totals);
        } else if (result.containsKey("freq_history")) {
            updateEvolutionChart(result);
        }
    }

    private void updateChartWithHistory(List<Tuple2<Integer, Integer>> history) {
        if (history == null || history.isEmpty()) {
            return;
        }
        XYSeries p1Series = new XYSeries("P1");
        XYSeries p2Series = new XYSeries("P2");
        for (int i = 0; i < history.size(); i++) {
            Tuple2<Integer, Integer> score = history.get(i);
            p1Series.add(i + 1, score.getFirst());
            p2Series.add(i + 1, score.getSecond());
        }
        XYSeriesCollection dataset = new XYSeriesCollection();
        dataset.addSeries(p1Series);
        dataset.addSeries(p2Series);
        JFreeChart chart = ChartFactory.createXYLineChart(
            "Score History",
            "Round",
            "Score",
            dataset,
            PlotOrientation.VERTICAL,
            true,
            true,
            false
        );
        chartPanel.setChart(chart);
    }

    private void updateChartWithTotals(Map<String, Double> totals) {
        if (totals == null || totals.isEmpty()) {
            return;
        }
        DefaultCategoryDataset dataset = new DefaultCategoryDataset();
        for (Map.Entry<String, Double> entry : totals.entrySet()) {
            dataset.addValue(entry.getValue(), "Score", entry.getKey());
        }
        JFreeChart chart = ChartFactory.createBarChart(
            "Tournament Totals",
            "Strategy",
            "Score",
            dataset,
            PlotOrientation.VERTICAL,
            false,
            true,
            false
        );
        chartPanel.setChart(chart);
    }

    private void updateEvolutionChart(Map<String, Object> result) {
        if (result == null || !result.containsKey("freq_history")) {
            return;
        }
        @SuppressWarnings("unchecked")
        List<Map<String, Double>> freqHistory = (List<Map<String, Double>>) result.get("freq_history");
        if (freqHistory == null || freqHistory.isEmpty()) {
            return;
        }
        XYSeriesCollection dataset = new XYSeriesCollection();
        Map<String, XYSeries> seriesMap = new LinkedHashMap<>();
        for (String strat : freqHistory.get(0).keySet()) {
            XYSeries series = new XYSeries(strat);
            seriesMap.put(strat, series);
            dataset.addSeries(series);
        }
        for (int gen = 0; gen < freqHistory.size(); gen++) {
            Map<String, Double> freq = freqHistory.get(gen);
            for (Map.Entry<String, XYSeries> entry : seriesMap.entrySet()) {
                double value = freq.getOrDefault(entry.getKey(), 0.0);
                entry.getValue().add(gen + 1, value);
            }
        }
        JFreeChart chart = ChartFactory.createXYLineChart(
            "Evolution Frequencies",
            "Generation",
            "Frequency",
            dataset,
            PlotOrientation.VERTICAL,
            true,
            true,
            false
        );
        chartPanel.setChart(chart);
    }

    private static class ChartPanel extends JPanel {
        private JFreeChart chart;

        private ChartPanel() {
            setPreferredSize(new Dimension(600, 260));
        }

        private void setChart(JFreeChart chart) {
            this.chart = chart;
            repaint();
        }

        @Override
        protected void paintComponent(Graphics g) {
            super.paintComponent(g);
            if (chart == null) {
                g.setColor(Color.DARK_GRAY);
                g.drawString("Run a simulation to see charts.", 10, 20);
                return;
            }
            chart.draw((Graphics2D) g, new Rectangle(0, 0, getWidth(), getHeight()));
        }
    }
}

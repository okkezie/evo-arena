package com.evoarena.web;

import com.evoarena.engine.GameTheoryEngine;
import com.evoarena.game.Game;
import com.evoarena.game.Tuple2;
import com.evoarena.network.NetworkGameClient;
import com.evoarena.network.NetworkGameServer;
import com.evoarena.strategy.Strategy;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.eclipse.jetty.server.Server;
import org.eclipse.jetty.server.Request;
import org.eclipse.jetty.server.handler.AbstractHandler;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.ServletException;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * Lightweight embedded web server for EvoArena.
 * Provides a browser UI and JSON APIs (based on the Python web_server.py functionality).
 */
public class EvoArenaWebServer {
    private static final ObjectMapper MAPPER = new ObjectMapper();

    public static void launch(int port) {
        try {
            Server server = new Server(port);
            server.setHandler(new EvoArenaHandler());
            server.start();
            System.out.println("Web UI running at http://127.0.0.1:" + port + "/");
            server.join();
        } catch (Exception e) {
            System.err.println("Failed to start web server: " + e.getMessage());
            e.printStackTrace();
        }
    }

    private static class EvoArenaHandler extends AbstractHandler {
        private final GameTheoryEngine engine;
        private final Map<String, Map<String, Object>> sessions = new ConcurrentHashMap<>();
        private final Map<String, NetworkSession> networkSessions = new ConcurrentHashMap<>();

        private EvoArenaHandler() throws IOException {
            this.engine = new GameTheoryEngine();
        }

        @Override
        public void handle(String target, Request baseRequest, HttpServletRequest request, HttpServletResponse response)
            throws IOException, ServletException {
            response.setCharacterEncoding("UTF-8");
            if ("/".equals(target)) {
                respondHtml(response, baseRequest);
                return;
            }

            if (target.startsWith("/api/")) {
                respondApi(target, baseRequest, request, response);
                return;
            }

            response.setStatus(HttpServletResponse.SC_NOT_FOUND);
            baseRequest.setHandled(true);
        }

        private void respondHtml(HttpServletResponse response, Request baseRequest) throws IOException {
            response.setStatus(HttpServletResponse.SC_OK);
            response.setContentType("text/html");
            String html = loadIndexHtml();
            response.getWriter().write(html);
            baseRequest.setHandled(true);
        }

        private void respondApi(String target, Request baseRequest, HttpServletRequest request, HttpServletResponse response)
            throws IOException {
            response.setHeader("Access-Control-Allow-Origin", "*");
            response.setHeader("Access-Control-Allow-Headers", "Content-Type");
            response.setHeader("Access-Control-Allow-Methods", "GET,POST,OPTIONS");
            if ("OPTIONS".equalsIgnoreCase(request.getMethod())) {
                response.setStatus(HttpServletResponse.SC_OK);
                baseRequest.setHandled(true);
                return;
            }
            response.setContentType("application/json");
            Map<String, Object> payload;
            try {
                if ("/api/config".equals(target) && "GET".equalsIgnoreCase(request.getMethod())) {
                    payload = handleConfig();
                } else if ("/api/simulate".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleSimulate(request);
                } else if ("/api/session/start".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleSessionStart(request);
                } else if ("/api/session/step".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleSessionStep(request);
                } else if ("/api/batch-run".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleBatchRun(request);
                } else if ("/api/batch-file".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = error("Batch file upload not supported in Java web mode yet.");
                } else if ("/api/network/host".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleNetworkHost(request);
                } else if ("/api/network/join".equals(target) && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleNetworkJoin(request);
                } else if (target.startsWith("/api/network/poll/") && "GET".equalsIgnoreCase(request.getMethod())) {
                    payload = handleNetworkPoll(target, request);
                } else if (target.startsWith("/api/network/move/") && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleNetworkMove(target, request);
                } else if (target.startsWith("/api/network/stop/") && "POST".equalsIgnoreCase(request.getMethod())) {
                    payload = handleNetworkStop(target);
                } else {
                    payload = error("Unknown endpoint");
                    response.setStatus(HttpServletResponse.SC_NOT_FOUND);
                }
            } catch (Exception e) {
                payload = error("Server error: " + e.getMessage());
                response.setStatus(HttpServletResponse.SC_INTERNAL_SERVER_ERROR);
            }

            response.getWriter().write(MAPPER.writeValueAsString(payload));
            baseRequest.setHandled(true);
        }

        private Map<String, Object> handleConfig() {
            Map<String, Object> data = new LinkedHashMap<>();
            data.put("games", new ArrayList<>(engine.getGames().keySet()));
            data.put("strategies", engine.getStrategyNames());
            Map<String, String> descriptions = new HashMap<>();
            for (Map.Entry<String, Game> entry : engine.getGames().entrySet()) {
                descriptions.put(entry.getKey(), entry.getValue().getDescription());
            }
            data.put("game_descriptions", descriptions);
            data.put("default_rounds", engine.getDefaultRounds());
            data.put("status", "ok");
            return data;
        }

        private Map<String, Object> handleSimulate(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            String game = (String) body.getOrDefault("game", "PD");
            int simType = ((Number) body.getOrDefault("sim_type", 0)).intValue();
            int mode = ((Number) body.getOrDefault("mode", 0)).intValue();
            String strat1 = (String) body.get("strat1");
            String strat2 = (String) body.get("strat2");
            int rounds = ((Number) body.getOrDefault("rounds", engine.getDefaultRounds())).intValue();
            double noise = ((Number) body.getOrDefault("noise", 0.0)).doubleValue();
            int roundsPerMatch = ((Number) body.getOrDefault("rounds_per_match", 100)).intValue();
            int repeats = ((Number) body.getOrDefault("repeats", 1)).intValue();

            Map<String, Object> result;
            if (simType == 0) {
                Map<String, Object> strat1Args = null;
                Map<String, Object> strat2Args = null;
                if ("StaticSequence".equals(strat1)) {
                    String raw = (String) body.getOrDefault("strat1_sequence", "");
                    List<String> sequence = parseSequence(engine, engine.getGames().get(game), raw, rounds);
                    strat1Args = new HashMap<>();
                    strat1Args.put("sequence", sequence);
                }
                if ("StaticSequence".equals(strat2)) {
                    String raw = (String) body.getOrDefault("strat2_sequence", "");
                    List<String> sequence = parseSequence(engine, engine.getGames().get(game), raw, rounds);
                    strat2Args = new HashMap<>();
                    strat2Args.put("sequence", sequence);
                }
                result = engine.playGame(game, mode, strat1, strat2, rounds, null, null, null, strat1Args, strat2Args, null, null);
            } else if (simType == 1) {
                Map<String, Object> strat1Args = null;
                Map<String, Object> strat2Args = null;
                if ("StaticSequence".equals(strat1)) {
                    String raw = (String) body.getOrDefault("strat1_sequence", "");
                    List<String> sequence = parseSequence(engine, engine.getGames().get(game), raw, rounds);
                    strat1Args = new HashMap<>();
                    strat1Args.put("sequence", sequence);
                }
                if ("StaticSequence".equals(strat2)) {
                    String raw = (String) body.getOrDefault("strat2_sequence", "");
                    List<String> sequence = parseSequence(engine, engine.getGames().get(game), raw, rounds);
                    strat2Args = new HashMap<>();
                    strat2Args.put("sequence", sequence);
                }
                result = engine.playGame(game, 0, strat1, strat2, rounds, null, null, null, strat1Args, strat2Args, null, null);
                result.put("noise", noise);
            } else if (simType == 2) {
                result = engine.roundRobinTournament(game, roundsPerMatch, repeats, noise);
            } else if (simType == 3) {
                int popSize = ((Number) body.getOrDefault("pop_size", 100)).intValue();
                int generations = ((Number) body.getOrDefault("generations", 30)).intValue();
                result = engine.evolutionarySimulation(game, popSize, generations, roundsPerMatch, noise);
            } else {
                return error("Unsupported sim_type in Java web mode");
            }

            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("status", "ok");
            payload.put("result", normalizeResult(result));
            return payload;
        }

        private Map<String, Object> handleSessionStart(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            String gameName = (String) body.getOrDefault("game", "PD");
            int mode = ((Number) body.getOrDefault("mode", 1)).intValue();
            String strat2 = (String) body.get("strat2");
            int rounds = ((Number) body.getOrDefault("rounds", engine.getDefaultRounds())).intValue();

            Map<String, Object> history = new HashMap<>();
            history.put("moves", new ArrayList<>());
            history.put("scores", Arrays.asList(0, 0));
            history.put("score_history", new ArrayList<>());
            history.put("p1_opp_history_abstract", new ArrayList<String>());
            history.put("p2_opp_history_abstract", new ArrayList<String>());
            history.put("round", 0);

            String sessionId = UUID.randomUUID().toString();
            Map<String, Object> session = new HashMap<>();
            session.put("game", gameName);
            session.put("mode", mode);
            session.put("strat2", strat2);
            session.put("rounds", rounds);
            session.put("history", history);
            sessions.put(sessionId, session);

            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "ok");
            payload.put("session_id", sessionId);
            return payload;
        }

        private Map<String, Object> handleSessionStep(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            String sessionId = (String) body.get("session_id");
            Map<String, Object> session = sessions.get(sessionId);
            if (session == null) {
                return error("Session not found");
            }

            String gameName = (String) session.get("game");
            int mode = ((Number) session.get("mode")).intValue();
            String strat2 = (String) session.get("strat2");
            @SuppressWarnings("unchecked")
            Map<String, Object> history = (Map<String, Object>) session.get("history");

            String p1Move = (String) body.get("p1_move");
            String p2Move = (String) body.get("p2_move");

            Map<String, Object> step = playGameStep(gameName, mode, p1Move, p2Move, strat2, history);
            @SuppressWarnings("unchecked")
            Map<String, Object> roundResult = (Map<String, Object>) step.get("round_result");
            session.put("history", step.get("history"));

            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "ok");
            payload.put("result", normalizeRoundResult(roundResult));

            int rounds = ((Number) session.get("rounds")).intValue();
            int currentRound = ((Number) roundResult.get("round")).intValue();
            if (currentRound >= rounds) {
                payload.put("final", normalizeResult(playGameFromMoves(gameName, mode, strat2, rounds,
                    extractMoveList(history, 0), extractMoveList(history, 1))));
                sessions.remove(sessionId);
            }

            return payload;
        }

        private Map<String, Object> handleBatchRun(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            return error("Batch runs are not available in Java web mode yet.");
        }

        private Map<String, Object> playGameStep(String gameName, int mode, String p1Move, String p2Move,
                                                 String strat2Name, Map<String, Object> history) {
            Game game = engine.getGames().get(gameName);
            if (game == null) {
                throw new IllegalArgumentException("Unknown game: " + gameName);
            }

            List<Object> moves = getHistoryList(history, "moves");
            List<Object> scores = getHistoryList(history, "scores");
            List<Object> scoreHistory = getHistoryList(history, "score_history");
            List<String> p1OppHistory = getHistoryStringList(history, "p1_opp_history_abstract");
            List<String> p2OppHistory = getHistoryStringList(history, "p2_opp_history_abstract");
            int round = ((Number) history.getOrDefault("round", 0)).intValue() + 1;

            String resolvedP1 = p1Move;
            String resolvedP2 = p2Move;
            if (mode == 1) {
                if (resolvedP2 == null || resolvedP2.isEmpty()) {
                    Strategy strat2 = engine.getStrategy(strat2Name);
                    String abstractMove = strat2.decide(p1OppHistory);
                    resolvedP2 = engine.abstractToConcrete(game, abstractMove);
                }
            }

            game.validateMove(resolvedP1);
            game.validateMove(resolvedP2);

            Tuple2<Integer, Integer> payoff = game.getPayoff(resolvedP1, resolvedP2);
            int p1Score = payoff.getFirst();
            int p2Score = payoff.getSecond();
            if (scores.size() >= 2) {
                p1Score += ((Number) scores.get(0)).intValue();
                p2Score += ((Number) scores.get(1)).intValue();
            }

            scores.clear();
            scores.add(p1Score);
            scores.add(p2Score);
            scoreHistory.add(List.of(p1Score, p2Score));
            moves.add(List.of(resolvedP1, resolvedP2));

            if (mode == 0 || mode == 1) {
                p2OppHistory.add(engine.concreteToAbstract(game, resolvedP2));
                p1OppHistory.add(engine.concreteToAbstract(game, resolvedP1));
            }

            history.put("round", round);
            history.put("moves", moves);
            history.put("scores", scores);
            history.put("score_history", scoreHistory);
            history.put("p1_opp_history_abstract", p1OppHistory);
            history.put("p2_opp_history_abstract", p2OppHistory);

            Map<String, Object> roundResult = new HashMap<>();
            roundResult.put("round", round);
            roundResult.put("p1_move", resolvedP1);
            roundResult.put("p2_move", resolvedP2);
            roundResult.put("payoff", payoff);
            roundResult.put("scores", new Tuple2<>(p1Score, p2Score));

            Map<String, Object> result = new HashMap<>();
            result.put("history", history);
            result.put("round_result", roundResult);
            return result;
        }

        private Map<String, Object> playGameFromMoves(String gameName, int mode, String strat2Name, int rounds,
                                                      List<String> p1Moves, List<String> p2Moves) {
            if (p1Moves == null || p2Moves == null || p1Moves.isEmpty()) {
                return error("No moves available.");
            }
            String resolvedStrat2 = strat2Name == null ? "Unknown" : strat2Name;
            List<String> p1Queue = new ArrayList<>(p1Moves);
            List<String> p2Queue = new ArrayList<>(p2Moves);
            Map<String, Object> result = engine.playGame(gameName, mode, null, resolvedStrat2, rounds,
                (game, player) -> p1Queue.remove(0),
                (game, player) -> p2Queue.remove(0),
                null,
                null,
                null,
                "P1",
                resolvedStrat2);
            Map<String, Object> payload = new HashMap<>();
            payload.putAll(result);
            return payload;
        }

        private List<Object> getHistoryList(Map<String, Object> history, String key) {
            Object value = history.get(key);
            if (value instanceof List<?> list) {
                return new ArrayList<>(list);
            }
            return new ArrayList<>();
        }

        @SuppressWarnings("unchecked")
        private List<String> getHistoryStringList(Map<String, Object> history, String key) {
            Object value = history.get(key);
            if (value instanceof List<?> list) {
                List<String> result = new ArrayList<>();
                for (Object item : list) {
                    result.add(String.valueOf(item));
                }
                return result;
            }
            return new ArrayList<>();
        }

        private Map<String, Object> handleNetworkHost(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            return createNetworkSession(true, body);
        }

        private Map<String, Object> handleNetworkJoin(HttpServletRequest request) throws IOException {
            Map<String, Object> body = readJson(request);
            return createNetworkSession(false, body);
        }

        private Map<String, Object> createNetworkSession(boolean host, Map<String, Object> body) {
            String gameName = (String) body.getOrDefault("game", "PD");
            String hostAddr = (String) body.getOrDefault("host", "127.0.0.1");
            int port = ((Number) body.getOrDefault("port", 0)).intValue();
            int rounds = ((Number) body.getOrDefault("rounds", engine.getDefaultRounds())).intValue();
            String playerType = (String) body.getOrDefault("player_type", "Human");
            String strategy = (String) body.getOrDefault("strategy", null);
            String sequence = (String) body.getOrDefault("sequence", "");

            String sessionId = UUID.randomUUID().toString();
            NetworkSession session = new NetworkSession(sessionId, host, hostAddr, port, gameName, rounds, playerType,
                strategy, sequence, engine);
            networkSessions.put(sessionId, session);
            session.start();

            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "ok");
            payload.put("web_session_id", sessionId);
            payload.put("port", session.getPort());
            return payload;
        }

        private Map<String, Object> handleNetworkPoll(String target, HttpServletRequest request) {
            String sessionId = target.substring("/api/network/poll/".length());
            NetworkSession session = networkSessions.get(sessionId);
            if (session == null) {
                return error("Network session not found");
            }
            int after = 0;
            try {
                after = Integer.parseInt(request.getParameter("after"));
            } catch (Exception ignored) {
            }

            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "ok");
            payload.put("game_status", session.getStatus());
            payload.put("log", session.readLog(after));
            payload.put("log_offset", session.getLogOffset());
            payload.put("valid_actions", session.getValidActions());
            payload.put("round_results", session.getRoundResults());
            payload.put("final_scores", session.getFinalScores());
            return payload;
        }

        private Map<String, Object> handleNetworkMove(String target, HttpServletRequest request) throws IOException {
            String sessionId = target.substring("/api/network/move/".length());
            NetworkSession session = networkSessions.get(sessionId);
            if (session == null) {
                return error("Network session not found");
            }
            Map<String, Object> body = readJson(request);
            String move = (String) body.get("move");
            session.submitMove(move);
            return ok();
        }

        private Map<String, Object> handleNetworkStop(String target) {
            String sessionId = target.substring("/api/network/stop/".length());
            NetworkSession session = networkSessions.remove(sessionId);
            if (session != null) {
                session.stop();
            }
            return ok();
        }

        private Map<String, Object> ok() {
            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "ok");
            return payload;
        }

        private Map<String, Object> error(String message) {
            Map<String, Object> payload = new HashMap<>();
            payload.put("status", "error");
            payload.put("message", message);
            return payload;
        }

        private Map<String, Object> readJson(HttpServletRequest request) throws IOException {
            try (InputStream input = request.getInputStream()) {
                return MAPPER.readValue(input, new TypeReference<Map<String, Object>>() {});
            }
        }

        private String loadIndexHtml() throws IOException {
            try (InputStream input = EvoArenaWebServer.class.getResourceAsStream("/web/index.html")) {
                if (input != null) {
                    return new String(input.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
                }
            }
            String fileContent = loadFromFilesystem();
            if (fileContent != null) {
                return extractPythonHtml(fileContent);
            }
            try (InputStream input = EvoArenaWebServer.class.getResourceAsStream("/web_server.py")) {
                if (input == null) {
                    return "<h1>Missing web resources</h1>";
                }
                String content = new String(input.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
                return extractPythonHtml(content);
            }
        }

        private String loadFromFilesystem() throws IOException {
            List<Path> candidates = List.of(
                Paths.get("web_server.py"),
                Paths.get("..", "web_server.py")
            );
            for (Path path : candidates) {
                if (Files.exists(path)) {
                    return Files.readString(path);
                }
            }
            return null;
        }

        private String extractPythonHtml(String content) {
            String marker = "@app.get(\"/\")";
            int start = content.indexOf(marker);
            if (start < 0) {
                return "<h1>Missing web resources</h1>";
            }
            int quoteStart = content.indexOf("\"\"\"", start);
            if (quoteStart < 0) {
                return "<h1>Missing web resources</h1>";
            }
            quoteStart += 3;
            int quoteEnd = content.indexOf("\"\"\"", quoteStart);
            if (quoteEnd < 0) {
                return "<h1>Missing web resources</h1>";
            }
            return content.substring(quoteStart, quoteEnd);
        }

        private Map<String, Object> normalizeResult(Map<String, Object> result) {
            Map<String, Object> normalized = new HashMap<>();
            for (Map.Entry<String, Object> entry : result.entrySet()) {
                Object value = entry.getValue();
                if (value instanceof Tuple2<?, ?> tuple) {
                    normalized.put(entry.getKey(), List.of(tuple.getFirst(), tuple.getSecond()));
                } else if (value instanceof List<?> list) {
                    normalized.put(entry.getKey(), normalizeList(list));
                } else if (value instanceof Map<?, ?> map) {
                    normalized.put(entry.getKey(), normalizeMap(map));
                } else if (value instanceof Map.Entry<?, ?> entryValue) {
                    Map<String, Object> entryMap = new HashMap<>();
                    entryMap.put("key", String.valueOf(entryValue.getKey()));
                    entryMap.put("value", entryValue.getValue());
                    normalized.put(entry.getKey(), entryMap);
                } else {
                    normalized.put(entry.getKey(), value);
                }
            }
            return normalized;
        }

        private List<Object> normalizeList(List<?> list) {
            List<Object> normalized = new ArrayList<>();
            for (Object item : list) {
                if (item instanceof Tuple2<?, ?> tuple) {
                    normalized.add(List.of(tuple.getFirst(), tuple.getSecond()));
                } else if (item instanceof Map<?, ?> map) {
                    normalized.add(normalizeMap(map));
                } else if (item instanceof Map.Entry<?, ?> entry) {
                    Map<String, Object> entryMap = new HashMap<>();
                    entryMap.put("key", String.valueOf(entry.getKey()));
                    entryMap.put("value", entry.getValue());
                    normalized.add(entryMap);
                } else {
                    normalized.add(item);
                }
            }
            return normalized;
        }

        private Map<String, Object> normalizeMap(Map<?, ?> map) {
            Map<String, Object> normalized = new HashMap<>();
            for (Map.Entry<?, ?> entry : map.entrySet()) {
                String key = String.valueOf(entry.getKey());
                Object value = entry.getValue();
                if (value instanceof Tuple2<?, ?> tuple) {
                    normalized.put(key, List.of(tuple.getFirst(), tuple.getSecond()));
                } else if (value instanceof List<?> list) {
                    normalized.put(key, normalizeList(list));
                } else {
                    normalized.put(key, value);
                }
            }
            return normalized;
        }

        @SuppressWarnings("unchecked")
        private List<String> extractMoveList(Map<String, Object> history, int index) {
            List<Object> moves = (List<Object>) history.get("moves");
            List<String> extracted = new ArrayList<>();
            for (Object entry : moves) {
                if (entry instanceof List<?> list && list.size() > index) {
                    extracted.add(String.valueOf(list.get(index)));
                } else if (entry instanceof Tuple2<?, ?> tuple) {
                    extracted.add(String.valueOf(index == 0 ? tuple.getFirst() : tuple.getSecond()));
                }
            }
            return extracted;
        }

        private Map<String, Object> normalizeRoundResult(Map<String, Object> round) {
            Map<String, Object> normalized = new HashMap<>();
            for (Map.Entry<String, Object> entry : round.entrySet()) {
                Object value = entry.getValue();
                if (value instanceof Tuple2<?, ?> tuple) {
                    normalized.put(entry.getKey(), List.of(tuple.getFirst(), tuple.getSecond()));
                } else {
                    normalized.put(entry.getKey(), value);
                }
            }
            return normalized;
        }
    }

    private static class NetworkSession {
        private final String id;
        private final boolean host;
        private final String hostAddr;
        private int port;
        private final String gameName;
        private final int rounds;
        private final String playerType;
        private final String strategy;
        private final String sequence;
        private final GameTheoryEngine engine;
        private final List<String> log = new CopyOnWriteArrayList<>();
        private final List<Map<String, Object>> roundResults = new CopyOnWriteArrayList<>();
        private final List<String> validActions = new CopyOnWriteArrayList<>();
        private volatile String status = "starting";
        private volatile Tuple2<Integer, Integer> finalScores;
        private volatile String pendingMove;

        private NetworkGameServer server;
        private NetworkGameClient client;

        private NetworkSession(String id, boolean host, String hostAddr, int port, String gameName, int rounds,
                               String playerType, String strategy, String sequence, GameTheoryEngine engine) {
            this.id = id;
            this.host = host;
            this.hostAddr = hostAddr;
            this.port = port;
            this.gameName = gameName;
            this.rounds = rounds;
            this.playerType = playerType;
            this.strategy = strategy;
            this.sequence = sequence;
            this.engine = engine;
        }

        private void start() {
            Thread thread = new Thread(this::runSession, "web-net-" + id);
            thread.setDaemon(true);
            thread.start();
        }

        private void runSession() {
            try {
                if (host) {
                    runHost();
                } else {
                    runClient();
                }
            } catch (Exception e) {
                log.add("Error: " + e.getMessage());
                status = "error";
            }
        }

        private void runHost() throws IOException {
            Game game = engine.getGames().get(gameName);
            validActions.clear();
            validActions.addAll(game.getValidActions());

            server = new NetworkGameServer(hostAddr, port);
            server.start();
            port = server.getPort();
            log.add("Hosting on " + hostAddr + ":" + port);
            status = "waiting";
            server.waitForClient();
            log.add("Client connected, handshake...");

            Map<String, Object> stratArgs = new HashMap<>();
            Strategy strat1 = null;
            if ("AI".equalsIgnoreCase(playerType)) {
                if ("StaticSequence".equals(strategy)) {
                    stratArgs.put("sequence", parseSequence(engine, game, sequence, rounds));
                }
                strat1 = engine.getStrategy(strategy, stratArgs);
            }

            Map<String, Object> config = new HashMap<>();
            config.put("type", "CONFIG");
            config.put("game_name", gameName);
            config.put("rounds", rounds);
            config.put("strat1_name", strategy);
            config.put("strat1_args", stratArgs);
            config.put("server_player_type", playerType);
            config.put("available_strats", engine.getStrategyNames());
            config.put("valid_actions", game.getValidActions());
            server.sendMessage(config);

            Map<String, Object> ready = server.receiveMessage();
            if (ready == null || !"READY".equals(ready.get("type"))) {
                status = "error";
                log.add("Client handshake failed");
                return;
            }

            Strategy strat2 = null;
            if ("AI".equalsIgnoreCase(String.valueOf(ready.get("client_player_type")))) {
                @SuppressWarnings("unchecked")
                Map<String, Object> strat2Args = (Map<String, Object>) ready.getOrDefault("strat2_args", new HashMap<>());
                strat2 = engine.getStrategy(String.valueOf(ready.get("strat2_name")), strat2Args);
            }

            List<String> p1Hist = new ArrayList<>();
            List<String> p2Hist = new ArrayList<>();
            int p1Score = 0;
            int p2Score = 0;

            status = "running";
            for (int round = 1; round <= rounds; round++) {
                String p1Move;
                if (strat1 != null) {
                    p1Move = engine.abstractToConcrete(game, strat1.decide(p2Hist));
                } else {
                    p1Move = requestMove();
                }

                if (p1Move == null) {
                    status = "error";
                    return;
                }

                server.sendMessage(Map.of("type", "REQUEST_MOVE"));
                Map<String, Object> moveMsg = server.receiveMessage();
                if (moveMsg == null || !"MOVE".equals(moveMsg.get("type"))) {
                    status = "error";
                    log.add("Failed to get client move");
                    return;
                }
                String p2Move = String.valueOf(moveMsg.get("move"));

                Tuple2<Integer, Integer> payoff = game.getPayoff(p1Move, p2Move);
                p1Score += payoff.getFirst();
                p2Score += payoff.getSecond();

                if (strat1 != null) {
                    p1Hist.add(engine.concreteToAbstract(game, p1Move));
                    p2Hist.add(engine.concreteToAbstract(game, p2Move));
                }
                if (strat2 != null) {
                    p1Hist.add(engine.concreteToAbstract(game, p1Move));
                    p2Hist.add(engine.concreteToAbstract(game, p2Move));
                }

                Map<String, Object> result = new HashMap<>();
                result.put("round", round);
                result.put("p1_move", p1Move);
                result.put("p2_move", p2Move);
                result.put("payoff", List.of(payoff.getFirst(), payoff.getSecond()));
                result.put("scores", List.of(p1Score, p2Score));
                roundResults.add(result);
                log.add("Round " + round + ": P1=" + p1Move + ", P2=" + p2Move +
                    " | Scores=(P1:" + p1Score + ", P2:" + p2Score + ")");

                server.sendMessage(Map.of("type", "ROUND_RESULT", "result", result));
            }

            server.sendMessage(Map.of("type", "GAME_OVER", "scores", List.of(p1Score, p2Score)));
            finalScores = new Tuple2<>(p1Score, p2Score);
            status = "done";
        }

        private void runClient() throws IOException {
            client = new NetworkGameClient();
            client.connect(hostAddr, port);
            if (!client.isConnected()) {
                status = "error";
                log.add("Failed to connect to server");
                return;
            }
            status = "running";
            log.add("Connected to server");

            Map<String, Object> config = client.receiveMessage();
            if (config == null || !"CONFIG".equals(config.get("type"))) {
                status = "error";
                log.add("Invalid server config");
                return;
            }

            String gameName = String.valueOf(config.get("game_name"));
            Game game = engine.getGames().get(gameName);
            validActions.clear();
            @SuppressWarnings("unchecked")
            List<String> actions = (List<String>) config.get("valid_actions");
            if (actions != null) {
                validActions.addAll(actions);
            }
            int rounds = ((Number) config.get("rounds")).intValue();

            Strategy strat2 = null;
            Map<String, Object> strat2Args = new HashMap<>();
            if ("AI".equalsIgnoreCase(playerType)) {
                if ("StaticSequence".equals(strategy)) {
                    strat2Args.put("sequence", parseSequence(engine, game, sequence, rounds));
                }
                strat2 = engine.getStrategy(strategy, strat2Args);
            }

            Map<String, Object> ready = new HashMap<>();
            ready.put("type", "READY");
            ready.put("strat2_name", strategy);
            ready.put("strat2_args", strat2Args);
            ready.put("client_player_type", playerType);
            client.sendMessage(ready);

            List<String> p1Hist = new ArrayList<>();
            List<String> p2Hist = new ArrayList<>();

            while (true) {
                Map<String, Object> msg = client.receiveMessage();
                if (msg == null) {
                    status = "done";
                    return;
                }
                String type = String.valueOf(msg.get("type"));
                if ("REQUEST_MOVE".equals(type)) {
                    String move;
                    if (strat2 != null) {
                        move = engine.abstractToConcrete(game, strat2.decide(p1Hist));
                    } else {
                        move = requestMove();
                    }
                    client.sendMessage(Map.of("type", "MOVE", "move", move));
                } else if ("ROUND_RESULT".equals(type)) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> result = (Map<String, Object>) msg.get("result");
                    roundResults.add(result);
                    log.add("Round " + result.get("round") + ": P1=" + result.get("p1_move") +
                        ", P2=" + result.get("p2_move"));
                    if (strat2 != null) {
                        p1Hist.add(engine.concreteToAbstract(game, String.valueOf(result.get("p1_move"))));
                        p2Hist.add(engine.concreteToAbstract(game, String.valueOf(result.get("p2_move"))));
                    }
                } else if ("GAME_OVER".equals(type)) {
                    @SuppressWarnings("unchecked")
                    List<Number> scores = (List<Number>) msg.get("scores");
                    if (scores != null && scores.size() == 2) {
                        finalScores = new Tuple2<>(scores.get(0).intValue(), scores.get(1).intValue());
                    }
                    status = "done";
                    return;
                }
            }
        }

        private String requestMove() {
            status = "move_needed";
            long start = System.currentTimeMillis();
            while (pendingMove == null) {
                if (System.currentTimeMillis() - start > 120_000) {
                    status = "error";
                    return null;
                }
                try {
                    Thread.sleep(200);
                } catch (InterruptedException ignored) {
                }
            }
            String move = pendingMove;
            pendingMove = null;
            status = "running";
            return move;
        }

        private void submitMove(String move) {
            this.pendingMove = move;
        }

        private void stop() {
            status = "stopped";
            try {
                if (server != null) {
                    server.close();
                }
                if (client != null) {
                    client.close();
                }
            } catch (Exception ignored) {
            }
        }

        private List<String> readLog(int after) {
            if (after < 0 || after > log.size()) {
                after = 0;
            }
            return new ArrayList<>(log.subList(after, log.size()));
        }

        private int getLogOffset() {
            return log.size();
        }

        private List<Map<String, Object>> getRoundResults() {
            return new ArrayList<>(roundResults);
        }

        private List<String> getValidActions() {
            return new ArrayList<>(validActions);
        }

        private String getStatus() {
            return status;
        }

        private Tuple2<Integer, Integer> getFinalScores() {
            return finalScores;
        }

        private int getPort() {
            return port;
        }
    }

    private static List<String> parseSequence(GameTheoryEngine engine, Game game, String raw, int rounds) {
        if (raw == null || raw.trim().isEmpty()) {
            throw new IllegalArgumentException("Sequence required for StaticSequence.");
        }
        List<String> abstractMoves = new ArrayList<>();
        List<String> valid = game.getValidActions();
        String[] parts = raw.split(",");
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
                throw new IllegalArgumentException("Invalid move in sequence: " + trimmed);
            }
            abstractMoves.add(engine.concreteToAbstract(game, concrete));
        }
        if (rounds > 0 && abstractMoves.size() != rounds) {
            throw new IllegalArgumentException("Sequence must contain exactly " + rounds + " moves.");
        }
        return abstractMoves;
    }
}

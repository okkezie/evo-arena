"""
EvoArena Web Server

Flask-based web interface for running EvoArena simulations via browser.
Provides endpoints for configuration, simulations, and basic gameplay.
"""

from __future__ import annotations

import json
import yaml
from typing import Any, Dict, List

from flask import Flask, jsonify, request

from engine import GameTheoryEngine


def _build_app() -> Flask:
    app = Flask(__name__)
    engine = GameTheoryEngine()

    def error_response(message: str, status: int = 400):
        return jsonify({"status": "error", "message": message}), status

    @app.get("/")
    def index():
        return """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>EvoArena Web</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    :root {
      --bg: #0f172a;
      --panel: #111827;
      --card: #1f2937;
      --accent: #38bdf8;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --border: rgba(148, 163, 184, 0.2);
      --success: #22c55e;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      font-family: "Inter", sans-serif;
      background: linear-gradient(160deg, #0f172a, #1e293b 60%);
      color: var(--text);
      min-height: 100vh;
    }

    header {
      padding: 28px 40px;
      background: rgba(15, 23, 42, 0.95);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 10;
    }

    header h1 {
      margin: 0;
      font-size: 28px;
      font-weight: 700;
    }

    header p {
      margin: 6px 0 0;
      color: var(--muted);
    }

    main {
      display: grid;
      grid-template-columns: 1.1fr 0.9fr;
      gap: 24px;
      padding: 24px 40px 40px;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px;
      box-shadow: 0 12px 32px rgba(15, 23, 42, 0.35);
    }

    .panel h2 {
      margin-top: 0;
      font-size: 20px;
    }

    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
      margin-bottom: 16px;
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 12px;
    }

    label {
      display: block;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 6px;
    }

    input, select, textarea {
      width: 100%;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.6);
      color: var(--text);
    }

    textarea { min-height: 120px; }

    button {
      background: var(--accent);
      color: #0f172a;
      border: none;
      padding: 10px 16px;
      border-radius: 10px;
      font-weight: 600;
      cursor: pointer;
    }

    button.secondary {
      background: transparent;
      color: var(--text);
      border: 1px solid var(--border);
    }

    .chart-wrap {
      height: 320px;
    }

    .status {
      font-size: 12px;
      color: var(--muted);
    }

    pre {
      background: rgba(15, 23, 42, 0.6);
      border-radius: 10px;
      padding: 14px;
      height: 240px;
      overflow: auto;
      color: #e0f2fe;
    }

    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(56, 189, 248, 0.15);
      border: 1px solid rgba(56, 189, 248, 0.4);
      padding: 6px 10px;
      border-radius: 999px;
      font-size: 12px;
      color: var(--accent);
    }

    .legend {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }

    @media (max-width: 1024px) {
      main { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>EvoArena Web Console</h1>
    <p>Run simulations with the same engine used by the desktop GUI. Results update in real time.</p>
  </header>
  <main>
    <section class="panel">
      <h2>Simulation Control</h2>
      <div class="card">
        <div class="grid">
          <div>
            <label for="game">Game</label>
            <select id="game"></select>
          </div>
          <div>
            <label for="sim_type">Simulation Type</label>
            <select id="sim_type">
              <option value="0">0: Basic Game</option>
              <option value="1">1: Repeated Match</option>
              <option value="2">2: Tournament</option>
              <option value="3">3: Evolution</option>
            </select>
          </div>
          <div>
            <label for="mode">Mode (Basic Game)</label>
            <select id="mode">
              <option value="0">0: Auto (AI vs AI)</option>
              <option value="1">1: Single (Human vs AI)</option>
              <option value="2">2: Multi (Human vs Human)</option>
            </select>
          </div>
          <div>
            <label for="rounds">Rounds</label>
            <input id="rounds" type="number" value="10" />
          </div>
          <div>
            <label for="noise">Noise</label>
            <input id="noise" type="number" step="0.01" value="0" />
          </div>
          <div id="rounds_per_match_div">
            <label for="rounds_per_match">Rounds / Match</label>
            <input id="rounds_per_match" type="number" value="100" />
          </div>
          <div id="repeats_div">
            <label for="repeats">Repeats</label>
            <input id="repeats" type="number" value="1" />
          </div>
          <div id="pop_size_div">
            <label for="pop_size">Population Size</label>
            <input id="pop_size" type="number" value="100" />
          </div>
          <div id="generations_div">
            <label for="generations">Generations</label>
            <input id="generations" type="number" value="30" />
          </div>
        </div>
        <div class="grid" style="margin-top:12px;">
          <div>
            <label for="strat1">Strategy 1</label>
            <select id="strat1"></select>
          </div>
          <div>
            <label for="strat2">Strategy 2</label>
            <select id="strat2"></select>
          </div>
          <div>
            <label for="plot">Plot</label>
            <select id="plot">
              <option value="true">Enabled</option>
              <option value="false">Disabled</option>
            </select>
          </div>
          <div style="align-self:end;">
            <button type="button" onclick="runSimulation(event)">Run Simulation</button>
          </div>
        </div>
        <p class="status" id="sim_status">Idle</p>
      </div>

      <div class="card" id="interactive_panel" style="display:none; margin-top:16px; border-top:1px solid var(--border); padding-top:16px;">
        <h3>Interactive Session</h3>
        <p class="status">Interactive moves appear when you start a human match.</p>
        <div id="play_area" style="display:none; margin-top:12px; border:1px solid var(--accent); padding:12px; border-radius:8px;">
            <p style="margin:0 0 8px 0; font-size:14px;">Session ID: <span id="session_id" style="color:var(--accent);"></span> | Round: <span id="current_round">0</span></p>
            <div class="grid">
                <div>
                    <label>P1 Move</label>
                    <input id="p1_step" type="text" placeholder="e.g. Hawk" />
                </div>
                <div id="p2_step_div" style="display:none;">
                    <label>P2 Move</label>
                    <input id="p2_step" type="text" placeholder="e.g. Dove" />
                </div>
                <div style="align-self:end;">
                    <button onclick="submitStep()">Submit Move</button>
                </div>
            </div>
            <div id="step_result" style="margin-top:10px; color: var(--success); font-weight:bold;"></div>
        </div>
      </div>

      <div class="card" id="batch_panel">
        <h3>Batch Runs</h3>
        <div class="grid">
            <div>
                <label>Option 1: Paste JSON Config</label>
                <textarea id="batch_config" placeholder='{"game": "PD", "sim_type": 1, "rounds": 10, "strat1":"TitForTat", "strat2":"AlwaysDefect"}'></textarea>
                <div style="margin-top:12px;">
                    <button onclick="runBatch()">Run Batch (Paste)</button>
                </div>
            </div>
            <div>
                <label>Option 2: Upload Config File (.json/.yaml)</label>
                <input type="file" id="batch_file" accept=".json,.yaml,.yml" />
                <div style="margin-top:12px;">
                    <button onclick="runBatchFile()">Run Batch (File)</button>
                </div>
            </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <h2>Results & Visuals</h2>
      <div class="card">
        <div class="legend" id="game_meta"></div>
      </div>
      <div class="card">
        <div class="grid" style="margin-bottom:12px; align-items:end;">
          <div>
            <label for="graph_type">Result Chart Type</label>
            <select id="graph_type" onchange="updateGraphType()">
              <option value="line">Line Chart</option>
              <option value="bar">Bar Chart</option>
              <option value="pie">Pie Chart</option>
              <option value="scatter">Scatter Plot</option>
            </select>
          </div>
        </div>
        <div class="chart-wrap">
          <canvas id="resultChart"></canvas>
        </div>
      </div>
      <div class="card">
        <h3>Raw Output</h3>
        <pre id="output">Run a simulation to see output.</pre>
      </div>
    </section>
  </main>

  <script>
    let chartInstance = null;
    let gameMeta = {};
    let lastResult = null;
    let currentSessionId = null;
    let interactiveRoundsTotal = 0;

    function setStatus(message, isSuccess=false) {
      const status = document.getElementById('sim_status');
      status.textContent = message;
      status.style.color = isSuccess ? '#22c55e' : '#94a3b8';
    }

    function updateGraphType() {
        if (lastResult) {
            renderResult(lastResult);
        }
    }

    function renderChart(chartConfig) {
      const ctx = document.getElementById('resultChart');
      if (chartInstance) {
        chartInstance.destroy();
      }
      chartInstance = new Chart(ctx, chartConfig);
    }

    function buildScoreHistoryChart(history, label1, label2, type='line') {
      const labels = history.map((_, idx) => `Round ${idx + 1}`);
      const bgColors = ['rgba(56, 189, 248, 0.5)', 'rgba(245, 158, 11, 0.5)'];
      
      const config = {
        type: type === 'scatter' ? 'line' : type,
        data: {
          labels,
          datasets: [
            { 
                label: label1, 
                data: history.map(h => h[0]), 
                borderColor: '#38bdf8', 
                backgroundColor: bgColors[0],
                tension: 0.2,
                showLine: type !== 'scatter'
            },
            { 
                label: label2, 
                data: history.map(h => h[1]), 
                borderColor: '#f59e0b', 
                backgroundColor: bgColors[1],
                tension: 0.2,
                showLine: type !== 'scatter'
            }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false }
      };
      
      if (type === 'pie') {
         // Aggregate total scores for pie
         const total1 = history[history.length-1][0];
         const total2 = history[history.length-1][1];
         config.data = {
             labels: [label1, label2],
             datasets: [{
                 data: [total1, total2],
                 backgroundColor: ['#38bdf8', '#f59e0b']
             }]
         };
      }
      
      return config;
    }

    function buildBarChart(labels, values, type='bar') {
       if (type === 'pie') {
           return {
               type: 'pie',
               data: {
                   labels: labels,
                   datasets: [{
                       data: values,
                       backgroundColor: ['#38bdf8', '#f59e0b', '#22c55e', '#f97316', '#a855f7']
                   }]
               },
               options: { responsive: true, maintainAspectRatio: false }
           };
       }
       
      return {
        type: type === 'scatter' ? 'bar' : type, // Scatter doesn't make sense for categorical bar data
        data: { labels, datasets: [{ label: 'Score', data: values, backgroundColor: '#38bdf8' }] },
        options: { responsive: true, maintainAspectRatio: false }
      };
    }

    function buildEvolutionChart(freqHistory, type='line') {
      const labels = freqHistory.map((_, idx) => `Gen ${idx + 1}`);
      const strategies = Object.keys(freqHistory[0] || {});
      const colors = ['#38bdf8', '#f472b6', '#22c55e', '#f97316', '#a855f7', '#eab308'];
      
      if (type === 'pie') {
          // Show distribution of last generation
          const lastGen = freqHistory[freqHistory.length - 1];
          return {
              type: 'pie',
              data: {
                  labels: strategies,
                  datasets: [{
                      data: strategies.map(s => lastGen[s]),
                      backgroundColor: colors
                  }]
              },
              options: { responsive: true, maintainAspectRatio: false }
          };
      }
      
      const datasets = strategies.map((name, i) => ({
        label: name,
        data: freqHistory.map(row => row[name] || 0),
        borderColor: colors[i % colors.length],
        backgroundColor: colors[i % colors.length],
        tension: 0.2,
        showLine: type !== 'scatter'
      }));
      
      return {
        type: type === 'scatter' ? 'line' : type,
        data: { labels, datasets },
        options: { responsive: true, maintainAspectRatio: false }
      };
    }

    function renderResult(result) {
        lastResult = result;
        const graphType = document.getElementById('graph_type').value;
        
        if (result.freq_history) {
          renderChart(buildEvolutionChart(result.freq_history, graphType));
        } else if (result.total_scores) {
          renderChart(buildBarChart(Object.keys(result.total_scores), Object.values(result.total_scores), graphType));
        } else if (result.score_history) {
          renderChart(buildScoreHistoryChart(result.score_history, 'P1', 'P2', graphType));
        } else if (result.scores) {
          renderChart(buildBarChart(['P1', 'P2'], result.scores, graphType));
        }
    }

    function updateMeta(game) {
      const meta = document.getElementById('game_meta');
      meta.innerHTML = '';
      if (gameMeta[game]) {
        const desc = document.createElement('span');
        desc.className = 'pill';
        desc.textContent = gameMeta[game];
        meta.appendChild(desc);
      }
    }

    async function loadConfig() {
      const res = await fetch('/api/config');
      const data = await res.json();
      gameMeta = data.game_descriptions || {};
      const gameSelects = ['game'];
      gameSelects.forEach(id => {
        const el = document.getElementById(id);
        if(!el) return;
        data.games.forEach(g => {
          const opt = document.createElement('option');
          opt.value = g;
          opt.text = g;
          el.appendChild(opt);
        });
      });
      const stratSelects = ['strat1', 'strat2'];
      stratSelects.forEach(id => {
        const el = document.getElementById(id);
        if(!el) return;
        data.strategies.forEach(s => {
          const opt = document.createElement('option');
          opt.value = s;
          opt.text = s;
          el.appendChild(opt);
        });
      });
      updateMeta(document.getElementById('game').value);
      
      // Setup sim type change listener for dynamic visibility
      document.getElementById('sim_type').addEventListener('change', updateFormVisibility);
      document.getElementById('mode').addEventListener('change', updateFormVisibility);
      updateFormVisibility(); // Initial call
    }
    
    function updateFormVisibility() {
        const simType = parseInt(document.getElementById('sim_type').value);
        const modeDiv = document.getElementById('mode').parentElement;
        const roundsDiv = document.getElementById('rounds').parentElement;
        const strat1Div = document.getElementById('strat1').parentElement;
        const strat2Div = document.getElementById('strat2').parentElement;
        const roundsPerMatchDiv = document.getElementById('rounds_per_match_div');
        const repeatsDiv = document.getElementById('repeats_div');
        const popSizeDiv = document.getElementById('pop_size_div');
        const generationsDiv = document.getElementById('generations_div');
        
        // Hide all initially
        modeDiv.style.display = 'none';
        roundsDiv.style.display = 'none';
        strat1Div.style.display = 'none';
        strat2Div.style.display = 'none';
        roundsPerMatchDiv.style.display = 'none';
        repeatsDiv.style.display = 'none';
        popSizeDiv.style.display = 'none';
        generationsDiv.style.display = 'none';
        document.getElementById('interactive_panel').style.display = 'none';
        document.getElementById('play_area').style.display = 'none';
        currentSessionId = null;
        interactiveRoundsTotal = 0;
        
        if (simType === 0) { // Basic Game
            modeDiv.style.display = 'block';
            roundsDiv.style.display = 'block';
            const mode = parseInt(document.getElementById('mode').value);
            if (mode === 0) { // Auto
                strat1Div.style.display = 'block';
                strat2Div.style.display = 'block';
            } else if (mode === 1) { // Single
                strat2Div.style.display = 'block';
                document.getElementById('interactive_panel').style.display = 'block';
                document.getElementById('p2_step_div').style.display = 'none';
            } else if (mode === 2) { // Multi
                document.getElementById('interactive_panel').style.display = 'block';
                document.getElementById('p2_step_div').style.display = 'block';
            }
        } else if (simType === 1) { // Repeated Match
            roundsDiv.style.display = 'block';
            strat1Div.style.display = 'block';
            strat2Div.style.display = 'block';
        } else if (simType === 2) { // Tournament
            roundsPerMatchDiv.style.display = 'block';
            repeatsDiv.style.display = 'block';
        } else if (simType === 3) { // Evolution
            popSizeDiv.style.display = 'block';
            generationsDiv.style.display = 'block';
            roundsPerMatchDiv.style.display = 'block';
        }
    }

    async function runSimulation(event) {
      if (event && event.preventDefault) event.preventDefault();
      const simType = parseInt(document.getElementById('sim_type').value);
      const mode = parseInt(document.getElementById('mode').value);

      if (simType === 0 && mode !== 0) {
        startSession();
        return;
      }

      setStatus('Running simulation...');
      const payload = {
        game: document.getElementById('game').value,
        sim_type: simType,
        mode: mode,
        strat1: document.getElementById('strat1').value,
        strat2: document.getElementById('strat2').value,
        rounds: parseInt(document.getElementById('rounds').value),
        noise: parseFloat(document.getElementById('noise').value),
        rounds_per_match: parseInt(document.getElementById('rounds_per_match').value),
        repeats: parseInt(document.getElementById('repeats').value),
        pop_size: parseInt(document.getElementById('pop_size').value),
        generations: parseInt(document.getElementById('generations').value),
        plot: document.getElementById('plot').value === 'true'
      };
      const res = await fetch('/api/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      document.getElementById('output').textContent = JSON.stringify(data, null, 2);
      updateMeta(payload.game);
      if (data.status === 'ok') {
        setStatus('Simulation completed', true);
        renderResult(data.result);
      } else {
        setStatus(data.message || 'Simulation failed');
      }
    }
    
    async function startSession() {
        const payload = {
            game: document.getElementById('game').value,
            mode: parseInt(document.getElementById('mode').value),
            strat2: document.getElementById('strat2').value,
            rounds: parseInt(document.getElementById('rounds').value)
        };
        const res = await fetch('/api/session/start', {
             method: 'POST',
             headers: { 'Content-Type': 'application/json' },
             body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.status === 'ok') {
            currentSessionId = data.session_id;
            interactiveRoundsTotal = parseInt(document.getElementById('rounds').value) || 0;
            document.getElementById('session_id').textContent = currentSessionId;
            document.getElementById('current_round').textContent = '0';
            document.getElementById('step_result').textContent = `Session Started. Enter up to ${interactiveRoundsTotal} rounds.`;
            document.getElementById('play_area').style.display = 'block';
            setStatus('Interactive session started', true);
        } else {
            alert('Failed to start session: ' + data.message);
        }
    }
    
    async function submitStep() {
        if (!currentSessionId) return;
        const roundNumber = parseInt(document.getElementById('current_round').textContent) || 0;
        if (interactiveRoundsTotal && roundNumber >= interactiveRoundsTotal) {
            document.getElementById('step_result').textContent = 'Round limit reached. Start a new session to continue.';
            return;
        }
        const payload = {
            session_id: currentSessionId,
            p1_move: document.getElementById('p1_step').value,
            p2_move: document.getElementById('p2_step').value
        };
        const res = await fetch('/api/session/step', {
             method: 'POST',
             headers: { 'Content-Type': 'application/json' },
             body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.status === 'ok') {
            const r = data.result;
            document.getElementById('current_round').textContent = r.round;
            document.getElementById('step_result').textContent = 
                `Round ${r.round}: P1=${r.p1_move}, P2=${r.p2_move} => Payoff ${r.payoff}`;
            
            // Update live chart? We need full history.
            // Ideally backend returns full history or we maintain it.
            // For now, let's just show raw result
            document.getElementById('output').textContent = JSON.stringify(r, null, 2);

            if (data.final) {
                setStatus('Interactive match complete', true);
                renderResult(data.final);
                document.getElementById('output').textContent = JSON.stringify(data.final, null, 2);
                document.getElementById('step_result').textContent += ' | Match complete.';
                currentSessionId = null;
            }
        } else {
            alert('Error: ' + data.message);
        }
    }
    
    async function runBatch() {
        try {
            const configStr = document.getElementById('batch_config').value;
            const config = JSON.parse(configStr);
            setStatus('Running batch...');
            const res = await fetch('/api/batch-run', {
                 method: 'POST',
                 headers: { 'Content-Type': 'application/json' },
                 body: JSON.stringify(config)
            });
            const data = await res.json();
            document.getElementById('output').textContent = JSON.stringify(data, null, 2);
            if (data.status === 'ok') {
                setStatus('Batch run completed', true);
                renderResult(data.result);
            } else {
                setStatus(data.message || 'Batch run failed');
            }
        } catch (e) {
            alert('Invalid JSON config: ' + e.message);
        }
    }

    async function runBatchFile() {
        const fileInput = document.getElementById('batch_file');
        const file = fileInput.files[0];
        if (!file) {
            alert('Please select a file first');
            return;
        }
        
        const formData = new FormData();
        formData.append('file', file);
        
        setStatus('Running batch from file...');
        try {
            const res = await fetch('/api/batch-file', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            document.getElementById('output').textContent = JSON.stringify(data, null, 2);
            if (data.status === 'ok') {
                setStatus('Batch run completed', true);
                renderResult(data.result);
            } else {
                setStatus(data.message || 'Batch run failed');
            }
        } catch (e) {
            setStatus('Error uploading file: ' + e.message);
        }
    }

    document.getElementById('game').addEventListener('change', (event) => updateMeta(event.target.value));
    loadConfig();
  </script>
</body>
</html>
"""

    @app.get("/api/config")
    def api_config():
        return jsonify({
            "games": list(engine.games.keys()),
            "strategies": engine.strategy_names,
            "default_rounds": engine.default_rounds,
            "game_descriptions": {name: game.description for name, game in engine.games.items()},
            "valid_actions": {name: game.valid_actions for name, game in engine.games.items()}
        })

    # Simple in-memory session storage for sequential games
    # session_id -> history dict
    game_sessions: Dict[str, Dict[str, Any]] = {}

    @app.post("/api/batch-run")
    def api_batch_run():
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")
        
        try:
            result = engine.run_from_config_dict(payload)
        except Exception as exc:
            return error_response(str(exc))
            
        return jsonify({"status": "ok", "result": result})

    @app.post("/api/batch-file")
    def api_batch_file():
        if 'file' not in request.files:
            return error_response("No file part")
        file = request.files['file']
        if file.filename == '':
            return error_response("No selected file")
        
        try:
            content = file.read().decode('utf-8')
            if file.filename.endswith('.json'):
                config = json.loads(content)
            elif file.filename.endswith(('.yaml', '.yml')):
                config = yaml.safe_load(content)
            else:
                return error_response("Unsupported file type. Use .json or .yaml")
                
            result = engine.run_from_config_dict(config)
            return jsonify({"status": "ok", "result": result})
        except Exception as e:
            return error_response(f"Error processing file: {str(e)}")

    @app.post("/api/session/start")
    def api_session_start():
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")
            
        import uuid
        session_id = str(uuid.uuid4())
        
        game_sessions[session_id] = {
            "moves": [],
            "scores": [0, 0],
            "score_history": [],
            "p1_opp_history_abstract": [],
            "p2_opp_history_abstract": [],
            "round": 0,
            "game": payload.get("game"),
            "mode": int(payload.get("mode", 1)),
            "strat2": payload.get("strat2"),
            "rounds": int(payload.get("rounds", engine.default_rounds))
        }
        
        return jsonify({"status": "ok", "session_id": session_id})

    @app.post("/api/session/step")
    def api_session_step():
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")
            
        session_id = payload.get("session_id")
        if not session_id or session_id not in game_sessions:
            return error_response("Invalid or missing session_id", 404)
            
        session = game_sessions[session_id]
        game_name = session["game"]
        mode = session["mode"]
        strat2_name = session["strat2"]
        rounds_limit = session.get("rounds", engine.default_rounds)
        
        if session["round"] >= rounds_limit:
            return error_response("Round limit reached", 400)
        
        p1_move = payload.get("p1_move")
        p2_move = payload.get("p2_move") # Only for mode 2
        
        try:
            result = engine.play_game_step(
                game_name,
                mode,
                p1_move,
                p2_move,
                strat2_name,
                session # Pass session as history, it gets updated in-place
            )
        except Exception as exc:
            return error_response(str(exc))
        
        round_result = result["round_result"]
        response = {"status": "ok", "result": round_result}
        if session["round"] >= rounds_limit:
            response["final"] = {
                "scores": tuple(session["scores"]),
                "moves": session["moves"],
                "score_history": session["score_history"]
            }
        
        return jsonify(response)

    @app.post("/api/simulate")
    def api_simulate():
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")

        game = payload.get("game")
        if not game:
            return error_response("'game' is required")
        if game not in engine.games:
            return error_response(f"Unknown game '{game}'")

        sim_type = int(payload.get("sim_type", 0))

        try:
            if sim_type == 0:
                mode = int(payload.get("mode", 0))
                strat1 = payload.get("strat1")
                strat2 = payload.get("strat2")
                rounds = int(payload.get("rounds", engine.default_rounds))
                result = engine.play_game(game, mode, strat1, strat2, rounds)
            elif sim_type == 1:
                strat1 = payload.get("strat1", "TitForTat")
                strat2 = payload.get("strat2", "AlwaysDefect")
                rounds = int(payload.get("rounds", 100))
                noise = float(payload.get("noise", 0.0))
                result = engine.repeated_match(game, strat1, strat2, rounds, noise)
            elif sim_type == 2:
                rounds_per_match = int(payload.get("rounds_per_match", 100))
                repeats = int(payload.get("repeats", 1))
                noise = float(payload.get("noise", 0.0))
                result = engine.round_robin_tournament(game, rounds_per_match, repeats, noise)
            elif sim_type == 3:
                pop_size = int(payload.get("pop_size", 100))
                generations = int(payload.get("generations", 30))
                rounds_per_match = int(payload.get("rounds_per_match", 50))
                noise = float(payload.get("noise", 0.0))
                plot = bool(payload.get("plot", True))
                result = engine.evolutionary_simulation(game, pop_size, generations, rounds_per_match, noise, plot)
            else:
                return error_response("Invalid sim_type (0-3)")
        except Exception as exc:
            return error_response(str(exc))

        return jsonify({"status": "ok", "result": result})

    @app.post("/api/play-moves")
    def api_play_moves():
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")

        game = payload.get("game")
        if not game:
            return error_response("'game' is required")
        if game not in engine.games:
            return error_response(f"Unknown game '{game}'")

        mode = int(payload.get("mode", 1))
        if mode not in (1, 2):
            return error_response("Mode must be 1 or 2 for play-moves")

        strat2 = payload.get("strat2") if mode == 1 else None
        rounds = payload.get("rounds")
        p1_moves = payload.get("p1_moves") or []
        p2_moves = payload.get("p2_moves") or []

        try:
            result = engine.play_game_from_moves(
                game,
                mode,
                strat1_name=None,
                strat2_name=strat2,
                rounds=rounds,
                p1_moves=p1_moves,
                p2_moves=p2_moves,
                verbose=False
            )
        except Exception as exc:
            return error_response(str(exc))

        return jsonify({"status": "ok", "result": result})

    return app


def launch_web(host: str = "127.0.0.1", port: int = 50002, debug: bool = False):
    app = _build_app()
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    launch_web()

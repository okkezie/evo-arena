"""
EvoArena Web Server

Flask-based web interface for running EvoArena simulations via browser.
Provides endpoints for configuration, simulations, basic gameplay, and network play.
"""

from __future__ import annotations

import json
import yaml
import threading
import uuid
import time
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request

from engine import GameTheoryEngine
from network import NetworkGameServer, NetworkGameClient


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
              <option value="4">4: Network Game</option>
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
          <div id="strat1_sequence_div" style="display:none;">
            <label for="strat1_sequence">Strategy 1 Sequence</label>
            <input id="strat1_sequence" type="text" placeholder="e.g. C,D,C,C,D" />
          </div>
          <div>
            <label for="strat2">Strategy 2</label>
            <select id="strat2"></select>
          </div>
          <div id="strat2_sequence_div" style="display:none;">
            <label for="strat2_sequence">Strategy 2 Sequence</label>
            <input id="strat2_sequence" type="text" placeholder="e.g. C,D,C,C,D" />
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

      <div class="card" id="network_panel" style="display:none;">
        <h3>Network Game</h3>
        <div class="grid">
          <div>
            <label for="net_role">Role</label>
            <select id="net_role" onchange="updateNetworkForm()">
              <option value="host">Host (Server / P1)</option>
              <option value="join">Join (Client / P2)</option>
            </select>
          </div>
          <div>
            <label for="net_player_type">Player Type</label>
            <select id="net_player_type" onchange="updateNetworkForm()">
              <option value="Human">Human</option>
              <option value="AI">AI</option>
            </select>
          </div>
          <div id="net_strat_div" style="display:none;">
            <label for="net_strategy">Strategy (AI)</label>
            <select id="net_strategy" onchange="updateNetworkForm()"></select>
          </div>
          <div id="net_seq_div" style="display:none;">
            <label for="net_sequence">Move Sequence (comma-separated)</label>
            <input id="net_sequence" type="text" placeholder="e.g. C,D,C,C,D" />
            <small style="color:var(--muted);">Required for StaticSequence. One move per round using the game's valid actions.</small>
          </div>
          <div>
            <label for="net_host">Host Address</label>
            <input id="net_host" type="text" value="127.0.0.1" />
          </div>
          <div>
            <label for="net_port">Port (0 = auto for host)</label>
            <input id="net_port" type="number" value="0" />
          </div>
          <div>
            <label for="net_rounds">Rounds</label>
            <input id="net_rounds" type="number" value="10" />
          </div>
          <div style="align-self:end;">
            <button type="button" onclick="startNetworkGame()">Start Network Game</button>
          </div>
        </div>
        <p class="status" id="net_status">Idle</p>

        <div id="net_play_area" style="display:none; margin-top:12px; border:1px solid var(--accent); padding:12px; border-radius:8px;">
          <p style="margin:0 0 8px 0; font-size:14px;">
            Network Session: <span id="net_session_label" style="color:var(--accent);"></span>
            | Status: <span id="net_game_status" style="color:var(--success);">…</span>
          </p>
          <div id="net_move_area" style="display:none; margin-bottom:10px;">
            <label>Your Move</label>
            <div id="net_move_buttons" class="grid" style="gap:6px;"></div>
          </div>
          <div style="margin-top:8px;">
            <button class="secondary" onclick="stopNetworkGame()">Stop Game</button>
          </div>
        </div>

        <div id="net_log_area" style="display:none; margin-top:12px;">
          <h4 style="margin:0 0 6px 0;">Game Log</h4>
          <pre id="net_log" style="height:180px;">Waiting…</pre>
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
      const canvas = document.getElementById('resultChart');
      const ctx = canvas.getContext('2d');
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
        
        // Build human-readable output
        let outputText = '';
        
        // Handle scores for basic/repeated match
        if (result.scores) {
            const scores = result.scores;
            const p1Score = Array.isArray(scores) ? scores[0] : scores.first || scores.getFirst?.() || 0;
            const p2Score = Array.isArray(scores) ? scores[1] : scores.second || scores.getSecond?.() || 0;
            
            outputText += `=== Match Results ===\n`;
            outputText += `P1 Score: ${p1Score}\n`;
            outputText += `P2 Score: ${p2Score}\n\n`;
            
            if (p1Score > p2Score) {
                outputText += `🏆 Player 1 WINS!\n`;
            } else if (p2Score > p1Score) {
                outputText += `🏆 Player 2 WINS!\n`;
            } else {
                outputText += `🤝 It's a DRAW!\n`;
            }
            
            // Check if player is human based on mode
            const mode = parseInt(document.getElementById('mode')?.value || 0);
            const simType = parseInt(document.getElementById('sim_type')?.value || 0);
            
            if (simType === 0) {
                if (mode === 1) {
                    // Human vs AI
                    if (p1Score > p2Score) {
                        outputText += `🎉 You WON against the AI!\n`;
                    } else if (p2Score > p1Score) {
                        outputText += `😔 You LOST to the AI.\n`;
                    } else {
                        outputText += `🤝 You TIED with the AI.\n`;
                    }
                } else if (mode === 0) {
                    // AI vs AI
                    const strat1 = document.getElementById('strat1')?.value || 'P1';
                    const strat2 = document.getElementById('strat2')?.value || 'P2';
                    if (p1Score > p2Score) {
                        outputText += `🤖 ${strat1} WINS against ${strat2}!\n`;
                    } else if (p2Score > p1Score) {
                        outputText += `🤖 ${strat2} WINS against ${strat1}!\n`;
                    } else {
                        outputText += `🤝 ${strat1} and ${strat2} TIED.\n`;
                    }
                }
            } else if (simType === 1) {
                // Repeated match
                const strat1 = document.getElementById('strat1')?.value || 'P1';
                const strat2 = document.getElementById('strat2')?.value || 'P2';
                if (p1Score > p2Score) {
                    outputText += `🤖 ${strat1} WINS against ${strat2}!\n`;
                } else if (p2Score > p1Score) {
                    outputText += `🤖 ${strat2} WINS against ${strat1}!\n`;
                } else {
                    outputText += `🤝 ${strat1} and ${strat2} TIED.\n`;
                }
            }
        }
        
        // Handle tournament results
        if (result.total_scores || result.totalScores) {
            const totals = result.total_scores || result.totalScores || {};
            const ranking = result.ranking || [];
            const rankingEntries = Array.isArray(ranking) ? ranking : Object.entries(ranking);
            
            outputText += `\n=== Tournament Leaderboard ===\n`;
            outputText += `Rank  Strategy                Total Score\n`;
            outputText += `----------------------------------------\n`;
            
            rankingEntries.forEach((entry, idx) => {
                const rank = idx + 1;
                const name = Array.isArray(entry) ? entry[0] : (entry.key || entry.name || 'Unknown');
                const score = Array.isArray(entry) ? entry[1] : (entry.value ?? entry.score ?? 0);
                outputText += `${rank.toString().padStart(4)}  ${String(name).padEnd(22)} ${Number(score).toFixed(1).padStart(10)}\n`;
            });
            
            if (rankingEntries.length > 0) {
                const winner = rankingEntries[0];
                const winnerName = Array.isArray(winner) ? winner[0] : (winner.key || winner.name || 'Unknown');
                outputText += `\n🏆 WINNER: ${winnerName}!\n`;
            }
        }
        
        // Handle evolution results
        if (result.freq_history || result.final_ranking) {
            const finalRanking = result.final_ranking || [];
            const finalEntries = Array.isArray(finalRanking) ? finalRanking : Object.entries(finalRanking);
            const winner = result.winner || (finalEntries[0] ? (Array.isArray(finalEntries[0]) ? finalEntries[0][0] : finalEntries[0].key) : 'Unknown');
            
            outputText += `\n=== Evolution Results ===\n`;
            outputText += `Final Strategy Frequencies:\n`;
            outputText += `Rank  Strategy                Frequency\n`;
            outputText += `----------------------------------------\n`;
            
            finalEntries.forEach((entry, idx) => {
                const rank = idx + 1;
                const name = Array.isArray(entry) ? entry[0] : (entry.key || entry.name || 'Unknown');
                const freq = Array.isArray(entry) ? entry[1] : (entry.value ?? entry.freq ?? 0);
                const pct = (Number(freq) * 100).toFixed(1);
                outputText += `${rank.toString().padStart(4)}  ${String(name).padEnd(22)} ${pct.padStart(9)}%\n`;
            });
            
            outputText += `\n🏆 DOMINANT STRATEGY: ${winner}!\n`;
        }
        
        // Show raw JSON in output area for reference
        if (outputText) {
            document.getElementById('output').textContent = outputText;
        } else {
            document.getElementById('output').textContent = JSON.stringify(result, null, 2);
        }
        
        // Render charts as before
        if (result.freq_history) {
          renderChart(buildEvolutionChart(result.freq_history, graphType));
        } else if (result.total_scores) {
          renderChart(buildBarChart(Object.keys(result.total_scores), Object.values(result.total_scores), graphType));
        } else if (result.totalScores) {
          renderChart(buildBarChart(Object.keys(result.totalScores), Object.values(result.totalScores), graphType));
        } else if (result.score_history) {
          renderChart(buildScoreHistoryChart(result.score_history, 'P1', 'P2', graphType));
        } else if (result.scoreHistory) {
          renderChart(buildScoreHistoryChart(result.scoreHistory, 'P1', 'P2', graphType));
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
      const stratSelects = ['strat1', 'strat2', 'net_strategy'];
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
      document.getElementById('strat1').addEventListener('change', updateSequenceVisibility);
      document.getElementById('strat2').addEventListener('change', updateSequenceVisibility);
      updateFormVisibility(); // Initial call
      updateSequenceVisibility();
    }
    
    function updateFormVisibility() {
        const simType = parseInt(document.getElementById('sim_type').value);
        const modeDiv = document.getElementById('mode').parentElement;
        const roundsDiv = document.getElementById('rounds').parentElement;
        const strat1Div = document.getElementById('strat1').parentElement;
        const strat2Div = document.getElementById('strat2').parentElement;
        const strat1SeqDiv = document.getElementById('strat1_sequence_div');
        const strat2SeqDiv = document.getElementById('strat2_sequence_div');
        const roundsPerMatchDiv = document.getElementById('rounds_per_match_div');
        const repeatsDiv = document.getElementById('repeats_div');
        const popSizeDiv = document.getElementById('pop_size_div');
        const generationsDiv = document.getElementById('generations_div');
        const networkPanel = document.getElementById('network_panel');
        
        // Hide all initially
        modeDiv.style.display = 'none';
        roundsDiv.style.display = 'none';
        strat1Div.style.display = 'none';
        strat2Div.style.display = 'none';
        roundsPerMatchDiv.style.display = 'none';
        repeatsDiv.style.display = 'none';
        popSizeDiv.style.display = 'none';
        generationsDiv.style.display = 'none';
        networkPanel.style.display = 'none';
        if (strat1SeqDiv) strat1SeqDiv.style.display = 'none';
        if (strat2SeqDiv) strat2SeqDiv.style.display = 'none';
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
                updateSequenceVisibility();
            } else if (mode === 1) { // Single
                strat2Div.style.display = 'block';
                updateSequenceVisibility();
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
            updateSequenceVisibility();
        } else if (simType === 2) { // Tournament
            roundsPerMatchDiv.style.display = 'block';
            repeatsDiv.style.display = 'block';
        } else if (simType === 3) { // Evolution
            popSizeDiv.style.display = 'block';
            generationsDiv.style.display = 'block';
            roundsPerMatchDiv.style.display = 'block';
        } else if (simType === 4) { // Network Game
            networkPanel.style.display = 'block';
            updateNetworkForm();
        }
    }

    async function runSimulation(event) {
      if (event && event.preventDefault) event.preventDefault();
      const simType = parseInt(document.getElementById('sim_type').value);
      const mode = parseInt(document.getElementById('mode').value);

      if (simType === 4) {
        // Network Game – handled by its own panel
        startNetworkGame();
        return;
      }

      if (simType === 0 && mode !== 0) {
        startSession();
        return;
      }

      updateSequenceVisibility();

      setStatus('Running simulation...');
      const payload = {
        game: document.getElementById('game').value,
        sim_type: simType,
        mode: mode,
        strat1: document.getElementById('strat1').value,
        strat2: document.getElementById('strat2').value,
        strat1_sequence: document.getElementById('strat1_sequence')?.value || '',
        strat2_sequence: document.getElementById('strat2_sequence')?.value || '',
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

    // ------------------------------------------------------------------
    // Network Game functions
    // ------------------------------------------------------------------
    let netWebSessionId = null;
    let netPollTimer = null;
    let netLogOffset = 0;

    function updateNetworkForm() {
        const pt = document.getElementById('net_player_type').value;
        const isAI = pt === 'AI';
        document.getElementById('net_strat_div').style.display = isAI ? 'block' : 'none';
        const strat = isAI ? document.getElementById('net_strategy').value : '';
        document.getElementById('net_seq_div').style.display =
            (isAI && strat === 'StaticSequence') ? 'block' : 'none';
    }

    function updateSequenceVisibility() {
        const strat1 = document.getElementById('strat1').value;
        const strat2 = document.getElementById('strat2').value;
        const strat1SeqDiv = document.getElementById('strat1_sequence_div');
        const strat2SeqDiv = document.getElementById('strat2_sequence_div');
        if (strat1SeqDiv) {
            strat1SeqDiv.style.display = strat1 === 'StaticSequence' ? 'block' : 'none';
        }
        if (strat2SeqDiv) {
            strat2SeqDiv.style.display = strat2 === 'StaticSequence' ? 'block' : 'none';
        }
    }

    async function startNetworkGame() {
        const role = document.getElementById('net_role').value;
        const playerType = document.getElementById('net_player_type').value;
        const strategy = document.getElementById('net_strategy').value;
        const host = document.getElementById('net_host').value;
        const port = parseInt(document.getElementById('net_port').value);
        const rounds = parseInt(document.getElementById('net_rounds').value);
        const game = document.getElementById('game').value;
        const sequence = document.getElementById('net_sequence').value.trim();

        const endpoint = role === 'host' ? '/api/network/host' : '/api/network/join';
        const payload = {
            game: game,
            host: host,
            port: port,
            rounds: rounds,
            player_type: playerType,
            strategy: strategy,
            sequence: sequence
        };

        document.getElementById('net_status').textContent = 'Starting…';
        document.getElementById('net_play_area').style.display = 'block';
        document.getElementById('net_log_area').style.display = 'block';
        document.getElementById('net_log').textContent = '';

        try {
            const res = await fetch(endpoint, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.status !== 'ok') {
                document.getElementById('net_status').textContent = 'Error: ' + (data.message || 'unknown');
                return;
            }
            netWebSessionId = data.web_session_id;
            netLogOffset = 0;

            let label = netWebSessionId.substring(0, 8);
            if (data.port) {
                label += ' | Port: ' + data.port;
            }
            document.getElementById('net_session_label').textContent = label;
            document.getElementById('net_status').textContent = role === 'host'
                ? 'Hosting – waiting for client to connect…'
                : 'Connecting to server…';

            // Start polling
            if (netPollTimer) clearInterval(netPollTimer);
            netPollTimer = setInterval(pollNetworkGame, 1000);
        } catch (e) {
            document.getElementById('net_status').textContent = 'Error: ' + e.message;
        }
    }

    async function pollNetworkGame() {
        if (!netWebSessionId) return;
        try {
            const res = await fetch('/api/network/poll/' + netWebSessionId + '?after=' + netLogOffset);
            const data = await res.json();
            if (data.status !== 'ok') return;

            // Append new log lines
            if (data.log && data.log.length > 0) {
                const logEl = document.getElementById('net_log');
                logEl.textContent += data.log.join(String.fromCharCode(10)) + String.fromCharCode(10);
                logEl.scrollTop = logEl.scrollHeight;
                netLogOffset = data.log_offset;
            }

            document.getElementById('net_game_status').textContent = data.game_status;

            // Show move buttons if move is needed
            if (data.game_status === 'move_needed') {
                showNetMoveButtons(data.valid_actions || []);
            } else {
                document.getElementById('net_move_area').style.display = 'none';
            }

            // Update output panel with round results
            if (data.round_results && data.round_results.length > 0) {
                document.getElementById('output').textContent = JSON.stringify(data.round_results, null, 2);
                // Build score history for chart
                const scoreHistory = data.round_results.map(r => r.scores);
                if (scoreHistory.length > 0) {
                    renderResult({score_history: scoreHistory});
                }
            }

            // Game done
            if (data.game_status === 'done' || data.game_status === 'error') {
                clearInterval(netPollTimer);
                netPollTimer = null;
                document.getElementById('net_status').textContent =
                    data.game_status === 'done' ? 'Game finished' : 'Error occurred';
                if (data.final_scores) {
                    const scores = data.final_scores;
                    const p1Score = Array.isArray(scores) ? scores[0] : scores.first || 0;
                    const p2Score = Array.isArray(scores) ? scores[1] : scores.second || 0;
                    let summary = `=== Network Game Over ===\n`;
                    summary += `P1 Score: ${p1Score}\n`;
                    summary += `P2 Score: ${p2Score}\n\n`;

                    const playerType = document.getElementById('net_player_type')?.value || 'Human';
                    const strategy = document.getElementById('net_strategy')?.value || 'P1';
                    const role = document.getElementById('net_role')?.value || 'host';

                    if (p1Score > p2Score) {
                        summary += `🏆 Player 1 WINS!\n`;
                    } else if (p2Score > p1Score) {
                        summary += `🏆 Player 2 WINS!\n`;
                    } else {
                        summary += `🤝 It's a DRAW!\n`;
                    }

                    if (playerType.toLowerCase() === 'human') {
                        // Assume local user is P1 when hosting, P2 when joining
                        const youAreP1 = role.toLowerCase() === 'host';
                        if (p1Score === p2Score) {
                            summary += `🤝 You TIED!\n`;
                        } else if ((youAreP1 && p1Score > p2Score) || (!youAreP1 && p2Score > p1Score)) {
                            summary += `🎉 You WON!\n`;
                        } else {
                            summary += `😔 You LOST.\n`;
                        }
                    } else {
                        // AI player using strategy
                        const displayName = strategy || (role.toLowerCase() === 'host' ? 'Player 1' : 'Player 2');
                        const aiIsP1 = role.toLowerCase() === 'host';
                        if (p1Score > p2Score) {
                            summary += aiIsP1 ? `🤖 ${displayName} (P1) wins!\n` : `🤖 Player 1 wins against ${displayName}!\n`;
                        } else if (p2Score > p1Score) {
                            summary += aiIsP1 ? `🤖 Player 2 wins against ${displayName}!\n` : `🤖 ${displayName} (P2) wins!\n`;
                        } else {
                            summary += `🤖 ${displayName} tied.\n`;
                        }
                    }

                    document.getElementById('output').textContent = summary;
                }
            }
        } catch (e) {
            // Polling error – ignore transient
        }
    }

    function showNetMoveButtons(validActions) {
        const area = document.getElementById('net_move_area');
        const container = document.getElementById('net_move_buttons');
        container.innerHTML = '';
        validActions.forEach(action => {
            const btn = document.createElement('button');
            btn.textContent = action;
            btn.onclick = () => submitNetMove(action);
            container.appendChild(btn);
        });
        area.style.display = 'block';
    }

    async function submitNetMove(move) {
        if (!netWebSessionId) return;
        document.getElementById('net_move_area').style.display = 'none';
        try {
            await fetch('/api/network/move/' + netWebSessionId, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({move: move})
            });
        } catch (e) {
            alert('Error submitting move: ' + e.message);
        }
    }

    async function stopNetworkGame() {
        if (!netWebSessionId) return;
        try {
            await fetch('/api/network/stop/' + netWebSessionId, {method: 'POST'});
        } catch (e) { /* ignore */ }
        if (netPollTimer) { clearInterval(netPollTimer); netPollTimer = null; }
        document.getElementById('net_status').textContent = 'Stopped';
        document.getElementById('net_game_status').textContent = 'stopped';
        netWebSessionId = null;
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

    # ------------------------------------------------------------------
    # Network play (Host / Join) – managed via background threads
    # ------------------------------------------------------------------
    # net_sessions stores state for each web-initiated network game.
    # Key = web_session_id (not the TCP session_id).
    net_sessions: Dict[str, Dict[str, Any]] = {}

    def _parse_net_sequence(
        raw: str, game, rounds: Optional[int]
    ) -> tuple:
        """
        Parse a comma-separated move sequence string for StaticSequence.
        Returns (abstract_moves_list, None) on success or (None, error_str) on failure.
        *game* may be None when called from the join endpoint before the CONFIG
        arrives; in that case move validation is skipped and moves are stored as-is.
        *rounds* is the required length; pass None to skip the length check
        (used for the client side where rounds are set by the server).
        """
        entries = [e.strip() for e in raw.split(",") if e.strip()]
        if not entries:
            hint = f": {game.valid_actions}" if game else ""
            return None, (
                "A move sequence is required for StaticSequence. "
                f"Enter comma-separated moves{hint}"
            )
        if rounds is not None and len(entries) != rounds:
            hint = f"Valid actions: {game.valid_actions}" if game else ""
            return None, (
                f"Sequence must contain exactly {rounds} moves (got {len(entries)}). {hint}"
            )
        if game is None:
            # No game context yet – store moves verbatim; validation happens
            # after the CONFIG is received and we know the valid actions.
            return entries, None
        action_map = {a.lower(): a for a in game.valid_actions}
        abstract_moves: List[str] = []
        for move in entries:
            lowered = move.lower()
            if lowered in action_map:
                concrete = action_map[lowered]
            elif move.upper() in ("C", "D"):
                concrete = engine._abstract_to_concrete(game, move.upper())
            else:
                return None, (
                    f"Invalid move '{move}'. Valid actions: {game.valid_actions}"
                )
            abstract_moves.append(engine._concrete_to_abstract(game, concrete))
        return abstract_moves, None

    @app.post("/api/network/host")
    def api_network_host():
        """
        Start a network game server in the background.
        The browser user is P1 (server side).
        Returns a web session id + the TCP host/port to share with the client.
        """
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")

        game_name = payload.get("game", "PD")
        if game_name not in engine.games:
            return error_response(f"Unknown game '{game_name}'")

        rounds = int(payload.get("rounds", engine.default_rounds))
        player_type = payload.get("player_type", "Human")  # Human or AI
        strat_name = payload.get("strategy") if player_type == "AI" else None
        host_addr = payload.get("host", "0.0.0.0")
        port_num = int(payload.get("port", 0))

        game = engine.games[game_name]

        # Parse StaticSequence before starting the server so we can return
        # a clean error to the browser immediately.
        strat_args: Dict[str, Any] = {}
        if strat_name == "StaticSequence":
            raw_seq = payload.get("sequence", "").strip()
            seq, err = _parse_net_sequence(raw_seq, game, rounds)
            if err:
                return error_response(err)
            strat_args = {"sequence": seq}

        web_sid = str(uuid.uuid4())

        server = NetworkGameServer(host=host_addr, port=port_num)
        server.start()

        sess: Dict[str, Any] = {
            "role": "server",
            "server": server,
            "client": None,
            "game_name": game_name,
            "rounds": rounds,
            "player_type": player_type,
            "strat_name": strat_name,
            "strat_args": strat_args,
            "status": "waiting",          # waiting | ready | playing | move_needed | done | error
            "log": [],                     # list of log strings
            "pending_move": None,          # move submitted by browser user
            "move_event": threading.Event(),
            "game_active": True,
            "round_results": [],           # accumulated round results
            "final_scores": None,
        }
        net_sessions[web_sid] = sess

        # Background thread: wait for client, handshake, then run game loop
        def _server_loop():
            try:
                sess["log"].append(f"Server listening on {server.host}:{server.port}")
                server.wait_for_client()
                if not sess["game_active"]:
                    return
                sess["log"].append("Client connected.")

                config_msg = {
                    "type": "CONFIG",
                    "game_name": game_name,
                    "rounds": rounds,
                    "strat1_name": strat_name,
                    "strat1_args": strat_args,
                    "server_player_type": player_type,
                    "available_strats": engine.strategy_names,
                    "valid_actions": game.valid_actions,
                }
                server.send_message(config_msg)

                ready = server.receive_message()
                if not ready or ready.get("type") != "READY":
                    sess["log"].append("Client handshake failed.")
                    sess["status"] = "error"
                    return

                client_player_type = ready.get("client_player_type", "Human")
                strat2_name = ready.get("strat2_name")
                sess["log"].append(f"Client ready (type={client_player_type}, strat={strat2_name}).")
                sess["status"] = "playing"

                # AI setup
                strat1_inst = engine._get_strategy(strat_name, **strat_args) if strat_name else None
                p1_hist: List[str] = []
                p2_hist: List[str] = []

                p1_score = 0
                p2_score = 0

                for rnd in range(1, rounds + 1):
                    if not sess["game_active"]:
                        break

                    # P1 move
                    if strat1_inst:
                        abs_m = strat1_inst.decide(p2_hist)
                        p1_move = engine._abstract_to_concrete(game, abs_m)
                    else:
                        # Need move from browser user
                        sess["status"] = "move_needed"
                        sess["move_event"].clear()
                        sess["move_event"].wait()
                        if not sess["game_active"]:
                            break
                        p1_move = sess["pending_move"]
                        sess["pending_move"] = None
                        sess["status"] = "playing"

                    # P2 move from remote client
                    server.send_message({"type": "REQUEST_MOVE"})
                    resp = server.receive_message()
                    if not resp or resp.get("type") != "MOVE":
                        sess["log"].append("Failed to get move from client.")
                        break
                    p2_move = resp["move"]

                    payoff = game.get_payoff(p1_move, p2_move)
                    p1_score += payoff[0]
                    p2_score += payoff[1]

                    if strat1_inst:
                        p1_hist.append(engine._concrete_to_abstract(game, p1_move))
                        p2_hist.append(engine._concrete_to_abstract(game, p2_move))

                    rr = {
                        "round": rnd,
                        "p1_move": p1_move,
                        "p2_move": p2_move,
                        "payoff": payoff,
                        "scores": [p1_score, p2_score],
                    }
                    sess["round_results"].append(rr)
                    server.send_message({"type": "ROUND_RESULT", "result": rr})
                    sess["log"].append(
                        f"Round {rnd}: P1={p1_move}, P2={p2_move} | "
                        f"Payoffs=({payoff[0]},{payoff[1]}) | Scores=(P1:{p1_score}, P2:{p2_score})"
                    )

                server.send_message({"type": "GAME_OVER", "scores": [p1_score, p2_score]})
                sess["final_scores"] = [p1_score, p2_score]
                sess["status"] = "done"
                sess["log"].append(f"Game Over. Final Scores: P1={p1_score}, P2={p2_score}")
            except Exception as exc:
                sess["log"].append(f"Server error: {exc}")
                sess["status"] = "error"
            finally:
                sess["game_active"] = False
                try:
                    server.close()
                except Exception:
                    pass

        threading.Thread(target=_server_loop, daemon=True).start()

        return jsonify({
            "status": "ok",
            "web_session_id": web_sid,
            "host": server.host,
            "port": server.port,
            "tcp_session_id": server.session_id,
        })

    @app.post("/api/network/join")
    def api_network_join():
        """
        Connect to a remote network game server as client (P2).
        Returns a web session id for polling.
        """
        try:
            payload: Dict[str, Any] = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")

        host = payload.get("host", "127.0.0.1")
        port = int(payload.get("port", 0))
        if port == 0:
            return error_response("Port is required to join a game")

        player_type = payload.get("player_type", "Human")
        strat_name = payload.get("strategy") if player_type == "AI" else None

        # For StaticSequence we can't validate the length yet (rounds come from
        # the server's CONFIG message), but we parse moves now so any invalid
        # action names are caught immediately before connecting.
        strat_args: Dict[str, Any] = {}
        if strat_name == "StaticSequence":
            raw_seq = payload.get("sequence", "").strip()
            seq, err = _parse_net_sequence(raw_seq, None, None)
            if err:
                return error_response(err)
            strat_args = {"sequence": seq}

        web_sid = str(uuid.uuid4())
        client = NetworkGameClient()

        sess: Dict[str, Any] = {
            "role": "client",
            "server": None,
            "client": client,
            "game_name": None,
            "rounds": 0,
            "player_type": player_type,
            "strat_name": strat_name,
            "strat_args": strat_args,
            "status": "connecting",
            "log": [],
            "pending_move": None,
            "move_event": threading.Event(),
            "game_active": True,
            "round_results": [],
            "final_scores": None,
        }
        net_sessions[web_sid] = sess

        def _client_loop():
            try:
                sess["log"].append(f"Connecting to {host}:{port}…")
                client.connect(host, port)
                if not client.connected:
                    sess["log"].append("Connection failed.")
                    sess["status"] = "error"
                    return

                sess["log"].append("Connected! Waiting for game config…")
                config = client.receive_message()
                if not config or config.get("type") != "CONFIG":
                    sess["log"].append("Invalid server handshake.")
                    sess["status"] = "error"
                    return

                game_name = config["game_name"]
                rounds = config["rounds"]
                game = engine.games[game_name]
                sess["game_name"] = game_name
                sess["rounds"] = rounds
                valid_actions = config.get("valid_actions", game.valid_actions)

                server_pt = config.get("server_player_type", "Human")
                strat1_name = config.get("strat1_name")
                sess["log"].append(f"Joined Game: {game_name} | Rounds: {rounds}")
                if server_pt == "AI":
                    sess["log"].append(f"Opponent is AI ({strat1_name}).")
                else:
                    sess["log"].append("Opponent is Human.")

                # Validate and convert the sequence now that we have game context.
                # Use a local variable to avoid a closure rebind issue with strat_args.
                resolved_strat_args = dict(strat_args)
                if strat_name == "StaticSequence":
                    raw_seq_entries = resolved_strat_args.get("sequence", [])
                    validated, err = _parse_net_sequence(
                        ",".join(raw_seq_entries), game, rounds
                    )
                    if err:
                        sess["log"].append(f"StaticSequence error: {err}")
                        sess["status"] = "error"
                        return
                    resolved_strat_args = {"sequence": validated}

                strat2_inst = engine._get_strategy(strat_name, **resolved_strat_args) if strat_name else None
                p1_hist: List[str] = []

                client.send_message({
                    "type": "READY",
                    "strat2_name": strat_name,
                    "strat2_args": resolved_strat_args,
                    "client_player_type": player_type,
                })
                sess["log"].append("Game started!")
                sess["status"] = "playing"

                while sess["game_active"]:
                    msg = client.receive_message()
                    if not msg:
                        sess["log"].append("Connection lost.")
                        break

                    mt = msg.get("type")

                    if mt == "REQUEST_MOVE":
                        if strat2_inst:
                            abs_m = strat2_inst.decide(p1_hist)
                            move = engine._abstract_to_concrete(game, abs_m)
                            sess["log"].append(f"AI ({strat_name}) plays: {move}")
                        else:
                            sess["status"] = "move_needed"
                            sess["move_event"].clear()
                            sess["move_event"].wait()
                            if not sess["game_active"]:
                                break
                            move = sess["pending_move"]
                            sess["pending_move"] = None
                            sess["status"] = "playing"
                        client.send_message({"type": "MOVE", "move": move})

                    elif mt == "ROUND_RESULT":
                        res = msg["result"]
                        if strat2_inst:
                            p1_hist.append(engine._concrete_to_abstract(game, res["p1_move"]))
                        sess["round_results"].append(res)
                        sess["log"].append(
                            f"Round {res['round']}: P1={res['p1_move']}, P2={res['p2_move']} | Scores={res['scores']}"
                        )

                    elif mt == "GAME_OVER":
                        scores = msg.get("scores")
                        sess["final_scores"] = scores
                        sess["status"] = "done"
                        if scores and len(scores) == 2:
                            p1s, p2s = scores
                            if p2s > p1s:
                                sess["log"].append("Game Over. You won!")
                            elif p2s < p1s:
                                sess["log"].append("Game Over. You lost!")
                            else:
                                sess["log"].append("Game Over. It's a draw!")
                        else:
                            sess["log"].append("Game Over!")
                        break

                    elif mt == "ERROR":
                        sess["log"].append(f"Server Error: {msg.get('message')}")
                        break

            except Exception as exc:
                sess["log"].append(f"Client error: {exc}")
                sess["status"] = "error"
            finally:
                sess["game_active"] = False
                try:
                    client.close()
                except Exception:
                    pass

        threading.Thread(target=_client_loop, daemon=True).start()

        return jsonify({"status": "ok", "web_session_id": web_sid})

    @app.get("/api/network/poll/<web_sid>")
    def api_network_poll(web_sid: str):
        """
        Poll the current state of a network game session.
        Returns status, new log lines, round results, and final scores.
        The client can pass ?after=N to only receive log lines after index N.
        """
        if web_sid not in net_sessions:
            return error_response("Unknown session", 404)
        sess = net_sessions[web_sid]
        after = int(request.args.get("after", 0))
        new_logs = sess["log"][after:]
        valid_actions: Optional[List[str]] = None
        if sess["game_name"] and sess["game_name"] in engine.games:
            valid_actions = engine.games[sess["game_name"]].valid_actions
        return jsonify({
            "status": "ok",
            "game_status": sess["status"],
            "game_name": sess["game_name"],
            "rounds": sess["rounds"],
            "log": new_logs,
            "log_offset": len(sess["log"]),
            "round_results": sess["round_results"],
            "final_scores": sess["final_scores"],
            "valid_actions": valid_actions,
        })

    @app.post("/api/network/move/<web_sid>")
    def api_network_move(web_sid: str):
        """Submit a move for the browser user in a network game."""
        if web_sid not in net_sessions:
            return error_response("Unknown session", 404)
        sess = net_sessions[web_sid]
        if sess["status"] != "move_needed":
            return error_response("No move is currently needed")
        try:
            payload = request.get_json(force=True)
        except Exception:
            return error_response("Invalid JSON payload")
        move = payload.get("move")
        if not move:
            return error_response("'move' is required")
        sess["pending_move"] = move
        sess["move_event"].set()
        return jsonify({"status": "ok"})

    @app.post("/api/network/stop/<web_sid>")
    def api_network_stop(web_sid: str):
        """Stop / cancel a network game session."""
        if web_sid not in net_sessions:
            return error_response("Unknown session", 404)
        sess = net_sessions[web_sid]
        sess["game_active"] = False
        sess["move_event"].set()  # unblock
        if sess.get("server"):
            try:
                sess["server"].close()
            except Exception:
                pass
        if sess.get("client"):
            try:
                sess["client"].close()
            except Exception:
                pass
        sess["status"] = "done"
        return jsonify({"status": "ok"})

    return app


def launch_web(host: str = "127.0.0.1", port: int = 50002, debug: bool = False):
    app = _build_app()
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    launch_web()

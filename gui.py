"""
EvoArena GUI Module

Provides a graphical user interface for the EvoArena game theory simulator.
Uses tkinter for cross-platform compatibility and threading for non-blocking simulations.

Features:
- Game selection (PD, Hawk-Dove, Stag Hunt)
- Simulation type selection (Basic Game, Repeated Match, Tournament, Evolution, Network Game)
- Dynamic parameter input based on simulation type
- Real-time output display with progress tracking
- Network play support (Host / Join over TCP)
- Error handling and user-friendly messages
- Threading to keep GUI responsive during long simulations

Author: EvoArena Development
"""

import sys
import os
import threading
from typing import Any, Dict, List, Optional, Callable
import traceback

# Try to import tkinter
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    # Create dummy classes to allow module import even without tkinter
    class tk:
        pass
    class ttk:
        pass
    class messagebox:
        pass
    class scrolledtext:
        pass

from engine import GameTheoryEngine
from network import NetworkGameServer, NetworkGameClient

# Optional plotting support for GUI (if matplotlib is available)
try:
    import matplotlib
    matplotlib.use("TkAgg", force=True)
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except Exception as e:
    print(f"[DEBUG] Matplotlib import failed: {e}")
    MATPLOTLIB_AVAILABLE = False
    plt = None
    FigureCanvasTkAgg = None


class SimulationProgressCallback:
    """Helper class to capture console output and progress updates from engine."""
    def __init__(self):
        self.messages: list[str] = []
        self.current_gen = 0
        self.total_gens = 0
        
    def add_message(self, msg: str):
        """Add a message to the progress log."""
        self.messages.append(msg)
        
    def clear(self):
        """Clear all messages."""
        self.messages.clear()
        self.current_gen = 0
        self.total_gens = 0


class EvoArenaGUI:
    """
    Graphical User Interface for EvoArena game theory simulator.
    Provides interactive controls for game selection, simulation configuration, and results visualization.
    """
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("EvoArena - Game Theory Simulator")
        self.root.geometry("900x750")
        self.root.resizable(True, True)
        
        # Initialize state variables first
        self.simulation_running = False
        self.simulation_thread: Optional[threading.Thread] = None
        self.progress_callback = SimulationProgressCallback()
        self.engine = None  # Will be initialized after UI is built
        self.main_thread = threading.current_thread()

        # Network play state
        self._net_server: Optional[NetworkGameServer] = None
        self._net_client: Optional[NetworkGameClient] = None
        self._net_thread: Optional[threading.Thread] = None
        self._net_move_event = threading.Event()
        self._net_pending_move: Optional[str] = None
        self._net_game_active = False
        self._net_valid_actions: List[str] = []
        
        # Build UI first (this must be done before engine initialization)
        self._build_ui()
        
        # Initialize engine in a background thread (avoid blocking UI)
        self.root.after(100, self._initialize_engine_async)
        
        # Show status message
        self.status_var.set("Loading engine...")
        
    def _initialize_engine_async(self):
        """Initialize the engine in a background thread to keep UI responsive."""
        def init_worker():
            try:
                engine = GameTheoryEngine()
                # Schedule UI updates on main thread
                self.root.after(0, self._on_engine_initialized, engine, None)
            except Exception as e:
                self.root.after(0, self._on_engine_initialized, None, e)
        
        threading.Thread(target=init_worker, daemon=True).start()
    
    def _on_engine_initialized(self, engine: Optional[GameTheoryEngine], error: Optional[Exception]):
        """Handle engine initialization completion on the main thread."""
        if error:
            messagebox.showerror("Engine Error", f"Failed to initialize engine: {error}\n\nCheck your configuration files.")
            self._log_output(f"ERROR: Failed to initialize engine: {error}")
            return
        
        self.engine = engine
        self._update_ui_with_engine()
        self._log_output("Engine initialized successfully")
        self._log_output(f"Available games: {list(self.engine.games.keys())}")
        self._log_output(f"Available strategies: {', '.join(self.engine.strategy_names)}")
        self.status_var.set("Ready")
        
        if not MATPLOTLIB_AVAILABLE:
            self._log_output("Plotting disabled: matplotlib or TkAgg backend is unavailable")
    
    def _update_ui_with_engine(self):
        """Update UI elements that depend on the engine."""
        if not self.engine:
            return
        
        # Update game dropdown
        games = list(self.engine.games.keys())
        self.game_combo['values'] = games
        if games:
            self.game_var.set(games[0])
        self._update_game_description()
        
        # Update strategy dropdowns
        self._build_param_widgets()
        
        # Enable buttons now that engine is ready
        self.start_button.config(state="normal")
        self.clear_button.config(state="normal")
    
    def _build_ui(self):
        """Build the main UI layout."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        # Layout rows: title, config, buttons, output, status
        main_frame.rowconfigure(0, weight=0)
        main_frame.rowconfigure(1, weight=0)
        main_frame.rowconfigure(2, weight=0)
        main_frame.rowconfigure(3, weight=1)
        main_frame.rowconfigure(4, weight=0)
        
        # Title
        title_label = ttk.Label(main_frame, text="EvoArena: Game Theory Simulator", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        # Force focus so mouse events are captured
        self.root.focus_force()
        self.root.update_idletasks()
        
        # Configuration panel (left side)
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=1, column=0, sticky="ew", pady=10)
        config_frame.columnconfigure(1, weight=1)
        
        # Game selection
        ttk.Label(config_frame, text="Game:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.game_var = tk.StringVar(value="Loading...")
        self.game_combo = ttk.Combobox(config_frame, textvariable=self.game_var, 
                                       values=["Loading..."], 
                                       state="readonly", width=30)
        self.game_combo.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.game_combo.bind("<<ComboboxSelected>>", self._on_game_changed)
        
        # Game description
        self.game_desc_label = ttk.Label(config_frame, text="", wraplength=400, 
                                        foreground="gray", font=("Arial", 9))
        self.game_desc_label.grid(row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=5)
        self._update_game_description()
        
        # Simulation type selection
        ttk.Label(config_frame, text="Simulation Type:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.sim_type_var = tk.IntVar(value=0)
        sim_type_combo = ttk.Combobox(config_frame, textvariable=self.sim_type_var,
                                      values=[
                                          "0: Basic Game (Human/AI)",
                                          "1: Single Repeated Match",
                                          "2: Round-Robin Tournament",
                                          "3: Evolutionary Simulation",
                                          "4: Network Game"
                                      ],
                                      state="readonly", width=30)
        sim_type_combo.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        sim_type_combo.bind("<<ComboboxSelected>>", self._on_sim_type_changed)
        
        # Parameters frame (will be dynamically updated)
        self.params_frame = ttk.LabelFrame(config_frame, text="Parameters", padding="10")
        self.params_frame.grid(row=3, column=0, columnspan=2, sticky="ew", padx=5, pady=10)
        self.params_frame.columnconfigure(1, weight=1)
        
        self.param_widgets: Dict[str, tk.Widget] = {}
        self._build_param_widgets()
        
        # Button frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, sticky="ew", pady=10)
        
        self.start_button = ttk.Button(button_frame, text="Start Simulation", 
                                      command=self._start_simulation, state="disabled")
        self.start_button.pack(side="left", padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop", command=self._stop_simulation, 
                                     state="disabled")
        self.stop_button.pack(side="left", padx=5)
        
        self.clear_button = ttk.Button(button_frame, text="Clear Output", 
                                      command=self._clear_output, state="disabled")
        self.clear_button.pack(side="left", padx=5)
        
        # Output panel (scrolled text)
        output_frame = ttk.LabelFrame(main_frame, text="Output & Results", padding="10")
        output_frame.grid(row=3, column=0, sticky="nsew", pady=10)
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        output_frame.rowconfigure(1, weight=1)
        
        self.output_text = scrolledtext.ScrolledText(output_frame, height=10, width=100,
                                                     state="normal", font=("Courier", 9))
        self.output_text.grid(row=0, column=0, sticky="nsew")
        
        # Plot area (for evolution results)
        self.plot_frame = ttk.Frame(output_frame)
        self.plot_frame.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, 
                              relief="sunken", anchor="w")
        status_bar.grid(row=4, column=0, sticky="ew", pady=(5, 0))
        
        # Output initial message
        self._log_output("GUI loaded. Initializing engine...")
        
        # Mouse diagnostics (helps in headless/remote issues)
        self.root.bind("<Button-1>", self._log_mouse_event)
        self.root.bind("<Motion>", self._log_mouse_motion)
        self.mouse_events_seen = 0
        self.mouse_motion_seen = 0
        
        # Schedule a diagnostic check for mouse event delivery
        self.root.after(3000, self._check_mouse_event_delivery)
        
    def _log_mouse_event(self, event):
        """Log mouse click events for diagnostics."""
        self.mouse_events_seen += 1
        if self.mouse_events_seen <= 5:
            self._log_output(f"Mouse click detected at ({event.x}, {event.y})")
    
    def _log_mouse_motion(self, event):
        """Log mouse motion events for diagnostics."""
        self.mouse_motion_seen += 1
        if self.mouse_motion_seen <= 5:
            self._log_output(f"Mouse motion detected at ({event.x}, {event.y})")
    
    def _check_mouse_event_delivery(self):
        """Warn if mouse events are not being delivered to the GUI."""
        if self.mouse_events_seen == 0 and self.mouse_motion_seen == 0:
            self._log_output(
                "WARNING: No mouse events detected. This usually indicates a system-level "
                "issue with GUI event delivery (Wayland/X11, display server, or input driver)."
            )
            self._log_output(
                "Try running from a terminal with: env GDK_BACKEND=x11 python main.py --gui"
            )
            self._log_output(
                "If you are on Wayland, switch to an Xorg session or disable Wayland for this run."
            )
    
    def _build_param_widgets(self):
        """Build parameter input widgets based on current simulation type."""
        # Clear existing widgets
        for widget in self.params_frame.winfo_children():
            widget.destroy()
        self.param_widgets.clear()
        
        # If engine not ready yet, show placeholder
        if not self.engine:
            ttk.Label(self.params_frame, text="Loading parameters...").grid(row=0, column=0, columnspan=2)
            return
        
        sim_type = self.sim_type_var.get()
        row = 0
        
        if sim_type == 0:
            # Basic game parameters
            self._add_param_widget("mode", "Mode (0=Auto, 1=Human vs AI, 2=Human vs Human):", 
                                  "spinbox", 0, 2, 0, row)
            row += 1
            self._add_param_widget("strat1", "Strategy 1:", "combobox", 
                                  self.engine.strategy_names, None, None, row)
            row += 1
            self._add_param_widget("strat2", "Strategy 2:", "combobox",
                                  self.engine.strategy_names, None, None, row)
            row += 1
            self._add_param_widget("rounds", "Rounds:", "spinbox", 1, 1000, 
                                  self.engine.default_rounds, row)
            
        elif sim_type == 1:
            # Repeated match parameters
            self._add_param_widget("strat1", "Strategy 1:", "combobox",
                                  self.engine.strategy_names, None, None, row)
            row += 1
            self._add_param_widget("strat2", "Strategy 2:", "combobox",
                                  self.engine.strategy_names, None, None, row)
            row += 1
            self._add_param_widget("rounds", "Rounds:", "spinbox", 1, 10000, 100, row)
            row += 1
            self._add_param_widget("noise", "Noise (0-0.2):", "scale", 0.0, 0.2, 0.0, row)
            
        elif sim_type == 2:
            # Tournament parameters
            self._add_param_widget("rounds_per_match", "Rounds per Match:", "spinbox", 
                                  1, 10000, 100, row)
            row += 1
            self._add_param_widget("repeats", "Repeats (for averaging):", "spinbox",
                                  1, 100, 1, row)
            row += 1
            self._add_param_widget("noise", "Noise (0-0.2):", "scale", 0.0, 0.2, 0.0, row)
            
        elif sim_type == 3:
            # Evolutionary simulation parameters
            self._add_param_widget("pop_size", "Population Size:", "spinbox",
                                  10, 500, 100, row)
            row += 1
            self._add_param_widget("generations", "Generations:", "spinbox",
                                  1, 200, 30, row)
            row += 1
            self._add_param_widget("rounds_per_match", "Rounds per Match:", "spinbox",
                                  1, 1000, 50, row)
            row += 1
            self._add_param_widget("noise", "Noise (0-0.2):", "scale", 0.0, 0.2, 0.0, row)
            row += 1
            self._add_param_widget("plot", "Show Frequency Plot:", "checkbox", None, None, 
                                  True, row)

        elif sim_type == 4:
            # Network game parameters – strategy and rounds are shown/hidden
            # dynamically based on role and player type selections.

            # Preserve current selections across rebuilds so the user
            # doesn't lose their choices when a dependent widget triggers
            # a rebuild.
            prev_role = self._net_prev_role if hasattr(self, "_net_prev_role") else "Host (Server)"
            prev_pt = self._net_prev_player_type if hasattr(self, "_net_prev_player_type") else "Human"
            prev_host = self._net_prev_host if hasattr(self, "_net_prev_host") else "127.0.0.1"
            prev_port = self._net_prev_port if hasattr(self, "_net_prev_port") else 0
            prev_rounds = self._net_prev_rounds if hasattr(self, "_net_prev_rounds") else (
                self.engine.default_rounds if self.engine else 10)
            prev_strat = self._net_prev_strategy if hasattr(self, "_net_prev_strategy") else None
            prev_seq = self._net_prev_sequence if hasattr(self, "_net_prev_sequence") else ""

            self._add_param_widget("net_role", "Role:", "combobox",
                                  ["Host (Server)", "Join (Client)"], None, prev_role, row)
            self.param_widgets["net_role"].bind(
                "<<ComboboxSelected>>", lambda _e: self._on_net_param_changed())
            row += 1

            self._add_param_widget("net_player_type", "Player Type:", "combobox",
                                  ["Human", "AI"], None, prev_pt, row)
            self.param_widgets["net_player_type"].bind(
                "<<ComboboxSelected>>", lambda _e: self._on_net_param_changed())
            row += 1

            is_ai = prev_pt == "AI"
            is_host = prev_role.startswith("Host")

            # Strategy – only when player type is AI
            if is_ai and self.engine:
                self._add_param_widget("net_strategy", "Strategy:", "combobox",
                                      self.engine.strategy_names, None, prev_strat, row)
                self.param_widgets["net_strategy"].bind(
                    "<<ComboboxSelected>>", lambda _e: self._on_net_param_changed())
                row += 1
                # Sequence input – only when StaticSequence is selected
                if prev_strat == "StaticSequence":
                    self._add_param_widget(
                        "net_sequence",
                        "Move Sequence (comma-separated):",
                        "entry", None, None, prev_seq, row,
                    )
                    row += 1

            # Rounds – only when hosting (server sets the round count)
            if is_host:
                self._add_param_widget("rounds", "Rounds:", "spinbox", 1, 1000,
                                      prev_rounds, row)
                row += 1

            self._add_param_widget("net_host", "Host Address:", "entry", None, None,
                                  prev_host, row)
            row += 1
            self._add_param_widget("net_port", "Port (0 = auto):", "spinbox", 0, 65535,
                                  prev_port, row)
    
    def _add_param_widget(self, param_name: str, label: str, widget_type: str, 
                         min_val: Any = None, max_val: Any = None, default: Any = None, 
                         row: int = 0):
        """Add a parameter input widget."""
        ttk.Label(self.params_frame, text=label).grid(row=row, column=0, sticky="w", 
                                                      padx=5, pady=5)
        
        if widget_type == "spinbox":
            widget = ttk.Spinbox(self.params_frame, from_=min_val, to=max_val, 
                                width=20)
            if default is not None:
                widget.delete(0, tk.END)
                widget.insert(0, str(default))
            widget.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
            
        elif widget_type == "combobox":
            widget = ttk.Combobox(self.params_frame, values=min_val, state="readonly", 
                                 width=20)
            if default is not None:
                widget.set(default)
            elif min_val:
                widget.set(min_val[0])
            widget.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
            
        elif widget_type == "scale":
            widget = ttk.Scale(self.params_frame, from_=min_val, to=max_val, 
                              orient="horizontal")
            if default is not None:
                widget.set(default)
            widget.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
            
        elif widget_type == "checkbox":
            var = tk.BooleanVar(value=default if default is not None else False)
            widget = ttk.Checkbutton(self.params_frame, variable=var)
            widget.grid(row=row, column=1, sticky="w", padx=5, pady=5)
            widget.var = var

        elif widget_type == "entry":
            widget = ttk.Entry(self.params_frame, width=22)
            if default is not None:
                widget.insert(0, str(default))
            widget.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
        
        self.param_widgets[param_name] = widget
    
    def _on_game_changed(self, event=None):
        """Handle game selection change."""
        self._update_game_description()
    
    def _update_game_description(self):
        """Update the game description label."""
        if not self.engine:
            self.game_desc_label.config(text="Loading game description...")
            return
        
        game_name = self.game_var.get()
        if game_name in self.engine.games:
            desc = self.engine.games[game_name].description
            self.game_desc_label.config(text=f"Description: {desc}")
        else:
            self.game_desc_label.config(text="")
    
    def _on_sim_type_changed(self, event=None):
        """Handle simulation type change."""
        # Extract the number from the combobox value (e.g., "0: Basic Game" -> 0)
        combo_value = event.widget.get() if event else ""
        if combo_value and combo_value[0].isdigit():
            self.sim_type_var.set(int(combo_value[0]))
        # Reset saved network selections when switching sim types
        if hasattr(self, "_net_prev_role"):
            del self._net_prev_role
        if hasattr(self, "_net_prev_player_type"):
            del self._net_prev_player_type
        self._build_param_widgets()

    def _on_net_param_changed(self):
        """Handle a change to the Role or Player Type combobox in Network Game mode.

        Saves the current widget values, then rebuilds the parameter panel so
        that strategy (AI-only) and rounds (Host-only) are shown or hidden
        as appropriate.
        """
        # Snapshot current values before the rebuild destroys the widgets
        w = self.param_widgets
        self._net_prev_role = w["net_role"].get() if "net_role" in w else "Host (Server)"
        self._net_prev_player_type = w["net_player_type"].get() if "net_player_type" in w else "Human"
        self._net_prev_host = w["net_host"].get() if "net_host" in w else "127.0.0.1"
        self._net_prev_strategy = w["net_strategy"].get() if "net_strategy" in w else None
        self._net_prev_sequence = w["net_sequence"].get() if "net_sequence" in w else ""
        try:
            self._net_prev_port = int(w["net_port"].get()) if "net_port" in w else 0
        except (ValueError, TypeError):
            self._net_prev_port = 0
        try:
            self._net_prev_rounds = int(w["rounds"].get()) if "rounds" in w else (
                self.engine.default_rounds if self.engine else 10)
        except (ValueError, TypeError):
            self._net_prev_rounds = self.engine.default_rounds if self.engine else 10

        self._build_param_widgets()

    def _get_param_values(self) -> Dict[str, Any]:
        """Extract parameter values from widgets."""
        params = {}
        for param_name, widget in self.param_widgets.items():
            if isinstance(widget, ttk.Spinbox):
                try:
                    params[param_name] = int(widget.get())
                except ValueError:
                    params[param_name] = float(widget.get())
            elif isinstance(widget, ttk.Combobox):
                params[param_name] = widget.get()
            elif isinstance(widget, ttk.Scale):
                params[param_name] = float(widget.get())
            elif isinstance(widget, ttk.Checkbutton):
                params[param_name] = widget.var.get()
            elif isinstance(widget, ttk.Entry):
                params[param_name] = widget.get()
        return params
    
    def _start_simulation(self):
        """Start the simulation in a separate thread."""
        if not self.engine:
            messagebox.showerror("Error", "Engine not initialized yet. Please wait a moment and try again.")
            return
        
        if self.simulation_running:
            messagebox.showwarning("Warning", "Simulation already running")
            return
        
        try:
            # Validate parameters
            game_name = self.game_var.get()
            sim_type = self.sim_type_var.get()
            params = self._get_param_values()
            
            # Network game (sim_type 4) has its own flow
            if sim_type == 4:
                self._start_network_game(game_name, params)
                return

            # Validate that game exists
            if game_name not in self.engine.games:
                messagebox.showerror("Error", f"Invalid game: {game_name}")
                return
            
            # Clear previous output
            self._clear_output()
            
            # Start simulation in separate thread
            self.simulation_running = True
            self.start_button.config(state="disabled")
            self.stop_button.config(state="normal")
            self.status_var.set("Running simulation...")
            
            self.simulation_thread = threading.Thread(
                target=self._run_simulation,
                args=(game_name, sim_type, params),
                daemon=True
            )
            self.simulation_thread.start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start simulation: {e}")
            self.simulation_running = False
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")
    
    def _run_simulation(self, game_name: str, sim_type: int, params: Dict[str, Any]):
        """Execute the simulation (runs in separate thread)."""
        try:
            self._log_output(f"=== Starting Simulation ===")
            self._log_output(f"Game: {game_name}")
            self._log_output(f"Simulation Type: {sim_type}")
            self._log_output(f"Parameters: {params}\n")
            
            result = None
            
            if sim_type == 0:
                # Basic game
                mode = params.get("mode", 0)
                strat1 = params.get("strat1") if mode == 0 else None
                strat2 = params.get("strat2") if mode in (0, 1) else None
                rounds = params.get("rounds", self.engine.default_rounds)
                
                self._log_output(f"Running basic game (mode={mode})...")
                result = self.engine.play_game(game_name, mode, strat1, strat2, rounds)
                
            elif sim_type == 1:
                # Repeated match
                strat1 = params.get("strat1", "TitForTat")
                strat2 = params.get("strat2", "AlwaysDefect")
                rounds = params.get("rounds", 100)
                noise = params.get("noise", 0.0)
                
                self._log_output(f"Running repeated match: {strat1} vs {strat2}...")
                result = self.engine.repeated_match(game_name, strat1, strat2, rounds, noise)
                
            elif sim_type == 2:
                # Tournament
                rounds_per_match = params.get("rounds_per_match", 100)
                repeats = params.get("repeats", 1)
                noise = params.get("noise", 0.0)
                
                self._log_output(f"Running round-robin tournament...")
                result = self.engine.round_robin_tournament(game_name, rounds_per_match, 
                                                           repeats, noise)
                
            elif sim_type == 3:
                # Evolutionary simulation
                pop_size = params.get("pop_size", 100)
                generations = params.get("generations", 30)
                rounds_per_match = params.get("rounds_per_match", 50)
                noise = params.get("noise", 0.0)
                plot = params.get("plot", True)
                
                self._log_output(f"Running evolutionary simulation...")
                # Disable matplotlib show in engine; we'll handle plotting in GUI
                result = self.engine.evolutionary_simulation(game_name, pop_size, 
                                                            generations, rounds_per_match, 
                                                            noise, False)
                
                # Show plot in GUI if enabled
                if plot and result and MATPLOTLIB_AVAILABLE:
                    self.root.after(0, self._show_evolution_plot, result["freq_history"], generations)
                elif plot and not MATPLOTLIB_AVAILABLE:
                    self._log_output("Plotting disabled: matplotlib not available")
            
            # Display results
            self._log_output(f"\n=== Simulation Complete ===")
            if result:
                self._log_output(f"Result: {result}")
            
            self.status_var.set("Simulation completed successfully")
            
        except Exception as e:
            error_msg = f"Error during simulation: {e}\n{traceback.format_exc()}"
            self._log_output(error_msg)
            self.status_var.set(f"Error: {str(e)}")
            messagebox.showerror("Simulation Error", str(e))
        
        finally:
            self.simulation_running = False
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")
    
    def _show_evolution_plot(self, freq_history: list[dict[str, float]], generations: int):
        """Show evolution plot inside the GUI."""
        if not MATPLOTLIB_AVAILABLE:
            return
        
        # Clear previous plot
        for widget in self.plot_frame.winfo_children():
            widget.destroy()
        
        # Create matplotlib figure
        fig = plt.Figure(figsize=(6, 3), dpi=100)
        ax = fig.add_subplot(111)
        
        gens = range(generations)
        for strat in freq_history[0].keys():
            freqs = [f[strat] for f in freq_history]
            ax.plot(gens, freqs, label=strat)
        
        ax.set_xlabel("Generation")
        ax.set_ylabel("Frequency")
        ax.set_title("Strategy Frequencies Over Evolution")
        ax.legend(fontsize=8, loc="upper right")
        ax.grid(True, alpha=0.3)
        
        # Embed in Tkinter
        canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
    
    def _stop_simulation(self):
        """Stop the running simulation or network game."""
        if self._net_game_active:
            self._cleanup_network()
            self._log_output("\n[Network game stopped]")
        elif self.simulation_thread and self.simulation_thread.is_alive():
            # Note: Python doesn't provide a clean way to forcefully stop a thread
            # The simulation will continue but we can disable the stop button
            self._log_output("\n[Simulation stop requested - will complete current operation]")
            self.status_var.set("Stop requested...")
        self.simulation_running = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
    
    # ------------------------------------------------------------------
    # Network Game support (sim_type 4)
    # ------------------------------------------------------------------

    def _cleanup_network(self):
        """Tear down any active network connections."""
        self._net_game_active = False
        self._net_move_event.set()  # unblock any waiting thread
        if self._net_server:
            try:
                self._net_server.close()
            except Exception:
                pass
            self._net_server = None
        if self._net_client:
            try:
                self._net_client.close()
            except Exception:
                pass
            self._net_client = None
        self.status_var.set("Ready")

    def _start_network_game(self, game_name: str, params: Dict[str, Any]):
        """Entry point for sim_type 4 – dispatch to host or join."""
        if game_name not in self.engine.games:
            messagebox.showerror("Error", f"Invalid game: {game_name}")
            return

        # If StaticSequence is chosen, parse the sequence NOW on the main
        # thread before launching the background thread, so we can show
        # validation errors via messagebox and avoid threading issues.
        strat_name = params.get("net_strategy")
        if strat_name == "StaticSequence":
            game = self.engine.games[game_name]
            role = params.get("net_role", "Host (Server)")
            is_host = role.startswith("Host")
            rounds = int(params.get("rounds", self.engine.default_rounds)) if is_host else None
            raw_seq = params.get("net_sequence", "").strip()
            parsed = self._parse_sequence_input(raw_seq, game, rounds)
            if parsed is None:
                return  # error already shown via messagebox
            params = dict(params)  # don't mutate the original
            params["strat_args"] = {"sequence": parsed}

        role = params.get("net_role", "Host (Server)")
        self._clear_output()
        self.simulation_running = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")

        if role.startswith("Host"):
            self._net_thread = threading.Thread(
                target=self._run_network_server, args=(game_name, params), daemon=True
            )
        else:
            self._net_thread = threading.Thread(
                target=self._run_network_client, args=(game_name, params), daemon=True
            )
        self._net_thread.start()

    def _parse_sequence_input(self, raw: str, game, rounds: Optional[int]) -> Optional[List[str]]:
        """
        Parse a comma-separated move sequence string into a list of abstract
        moves ('C'/'D').  Shows a messagebox on error and returns None.
        *rounds* is the required length; pass None to skip the length check
        (used for the client side where rounds are set by the server).
        """
        if not raw:
            messagebox.showerror(
                "StaticSequence Error",
                "A move sequence is required for the StaticSequence strategy.\n"
                f"Enter comma-separated moves using the game's valid actions: {game.valid_actions}",
            )
            return None

        engine = self.engine
        action_map = {a.lower(): a for a in game.valid_actions}
        entries = [e.strip() for e in raw.split(",") if e.strip()]

        if rounds is not None and len(entries) != rounds:
            messagebox.showerror(
                "StaticSequence Error",
                f"Sequence must contain exactly {rounds} moves "
                f"(got {len(entries)}).\nValid actions: {game.valid_actions}",
            )
            return None

        abstract_moves: List[str] = []
        for move in entries:
            lowered = move.lower()
            if lowered in action_map:
                concrete = action_map[lowered]
            elif move.upper() in ("C", "D"):
                concrete = engine._abstract_to_concrete(game, move.upper())
            else:
                messagebox.showerror(
                    "StaticSequence Error",
                    f"Invalid move '{move}'.\nValid actions: {game.valid_actions}",
                )
                return None
            abstract_moves.append(engine._concrete_to_abstract(game, concrete))

        return abstract_moves

    # ---- Server (Host) ----

    def _run_network_server(self, game_name: str, params: Dict[str, Any]):
        """Background thread: host a network game as server (P1)."""
        try:
            engine = self.engine
            game = engine.games[game_name]
            host = params.get("net_host", "0.0.0.0")
            port = int(params.get("net_port", 0))
            rounds = int(params.get("rounds", engine.default_rounds))
            player_type = params.get("net_player_type", "Human")
            is_ai = player_type == "AI"
            strat_name = params.get("net_strategy") if is_ai else None
            strat_args = params.get("strat_args", {}) if is_ai else {}

            self._net_valid_actions = game.valid_actions

            server = NetworkGameServer(host=host, port=port)
            self._net_server = server
            self._net_game_active = True
            server.start()

            self._log_output("=== Network Game: Server Mode ===")
            self._log_output(f"Host: {server.host}  Port: {server.port}")
            self._log_output(f"Session ID: {server.session_id}")
            self._log_output("Share the Host and Port with the client player.")
            self.status_var.set(f"Hosting on port {server.port} – waiting for client…")

            server.wait_for_client()
            if not self._net_game_active:
                return
            self._log_output("Client connected! Performing handshake…")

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
                self._log_output("Client handshake failed.")
                self._cleanup_network()
                return

            strat2_name = ready.get("strat2_name")
            strat2_args = ready.get("strat2_args") or {}
            client_player_type = ready.get("client_player_type", "Human")

            if client_player_type == "AI":
                self._log_output(f"Client is playing as AI ({strat2_name}).")
            else:
                self._log_output("Client is playing as Human.")

            # Prepare local AI strategy if server is AI
            strat1_instance = engine._get_strategy(strat_name, **strat_args) if strat_name else None
            p1_history_abstract: List[str] = []
            p2_history_abstract: List[str] = []

            self.status_var.set("Network game in progress…")
            self._log_output(f"\nStarting Network Game ({game_name}, {rounds} rounds)…\n")

            p1_score = 0
            p2_score = 0

            for round_num in range(1, rounds + 1):
                if not self._net_game_active:
                    break

                # --- P1 move (server side) ---
                if is_ai and strat1_instance:
                    abs_move = strat1_instance.decide(p2_history_abstract)
                    p1_move = engine._abstract_to_concrete(game, abs_move)
                else:
                    p1_move = self._gui_get_move(game, f"P1 (You) – Round {round_num}")
                    if p1_move is None:
                        break

                # --- P2 move (from client) ---
                server.send_message({"type": "REQUEST_MOVE"})
                resp = server.receive_message()
                if not resp or resp.get("type") != "MOVE":
                    self._log_output("Failed to get move from client.")
                    break
                p2_move = resp["move"]

                payoff = game.get_payoff(p1_move, p2_move)
                p1_score += payoff[0]
                p2_score += payoff[1]

                # Update abstract histories for AI
                if strat1_instance:
                    p1_history_abstract.append(engine._concrete_to_abstract(game, p1_move))
                    p2_history_abstract.append(engine._concrete_to_abstract(game, p2_move))

                result_msg = {
                    "round": round_num,
                    "p1_move": p1_move,
                    "p2_move": p2_move,
                    "payoff": payoff,
                    "scores": (p1_score, p2_score),
                }
                server.send_message({"type": "ROUND_RESULT", "result": result_msg})
                self._log_output(
                    f"Round {round_num}: P1={p1_move}, P2={p2_move} | "
                    f"Payoffs=({payoff[0]},{payoff[1]}) | Scores=(P1:{p1_score}, P2:{p2_score})"
                )

            server.send_message({"type": "GAME_OVER", "scores": (p1_score, p2_score)})
            if p1_score > p2_score:
                self._log_output("\nGame Over. You won!")
            elif p1_score < p2_score:
                self._log_output("\nGame Over. You lost!")
            else:
                self._log_output("\nGame Over. It's a draw!")

        except Exception as e:
            self._log_output(f"Network server error: {e}\n{traceback.format_exc()}")
        finally:
            self._cleanup_network()
            self.simulation_running = False
            self.root.after(0, lambda: self.start_button.config(state="normal"))
            self.root.after(0, lambda: self.stop_button.config(state="disabled"))

    # ---- Client (Join) ----

    def _run_network_client(self, game_name_ignored: str, params: Dict[str, Any]):
        """Background thread: join a network game as client (P2)."""
        try:
            engine = self.engine
            host = params.get("net_host", "127.0.0.1")
            port = int(params.get("net_port", 0))
            player_type = params.get("net_player_type", "Human")
            is_ai = player_type == "AI"
            strat_name = params.get("net_strategy") if is_ai else None
            strat_args = params.get("strat_args", {}) if is_ai else {}

            if port == 0:
                self._log_output("Error: Port is required when joining as client.")
                return

            client = NetworkGameClient()
            self._net_client = client
            self._net_game_active = True
            self._log_output(f"Connecting to {host}:{port}…")
            self.status_var.set(f"Connecting to {host}:{port}…")
            client.connect(host, port)
            if not client.connected:
                self._log_output("Connection failed.")
                self._cleanup_network()
                return

            self._log_output("Connected! Waiting for game config…")
            config = client.receive_message()
            if not config or config.get("type") != "CONFIG":
                self._log_output("Invalid server handshake.")
                self._cleanup_network()
                return

            game_name = config["game_name"]
            rounds = config["rounds"]
            game = engine.games[game_name]
            self._net_valid_actions = config.get("valid_actions", game.valid_actions)

            server_player_type = config.get("server_player_type", "Human")
            strat1_name = config.get("strat1_name")
            self._log_output(f"Joined Game: {game_name} | Rounds: {rounds}")
            if server_player_type == "AI":
                self._log_output(f"Opponent is AI ({strat1_name}).")
            else:
                self._log_output("Opponent is Human.")

            strat2_instance = engine._get_strategy(strat_name, **strat_args) if strat_name else None
            p1_history_abstract: List[str] = []

            client.send_message({
                "type": "READY",
                "strat2_name": strat_name,
                "strat2_args": strat_args,
                "client_player_type": player_type,
            })
            self._log_output("Game started!\n")
            self.status_var.set("Network game in progress…")

            while self._net_game_active:
                msg = client.receive_message()
                if not msg:
                    self._log_output("Connection lost.")
                    break

                msg_type = msg.get("type")

                if msg_type == "REQUEST_MOVE":
                    if strat2_instance:
                        abs_move = strat2_instance.decide(p1_history_abstract)
                        move = engine._abstract_to_concrete(game, abs_move)
                        self._log_output(f"AI ({strat_name}) plays: {move}")
                    else:
                        move = self._gui_get_move(game, "P2 (You)")
                        if move is None:
                            break
                    client.send_message({"type": "MOVE", "move": move})

                elif msg_type == "ROUND_RESULT":
                    res = msg["result"]
                    p1_m = res["p1_move"]
                    p2_m = res["p2_move"]
                    if strat2_instance:
                        p1_history_abstract.append(engine._concrete_to_abstract(game, p1_m))
                    self._log_output(
                        f"Round {res['round']}: P1={p1_m}, P2={p2_m} | Scores={res['scores']}"
                    )

                elif msg_type == "GAME_OVER":
                    scores = msg.get("scores")
                    if scores and len(scores) == 2:
                        p1_score, p2_score = scores
                        if p2_score > p1_score:
                            self._log_output("\nGame Over. You won!")
                        elif p2_score < p1_score:
                            self._log_output("\nGame Over. You lost!")
                        else:
                            self._log_output("\nGame Over. It's a draw!")
                    else:
                        self._log_output("\nGame Over!")
                    break

                elif msg_type == "ERROR":
                    self._log_output(f"Server Error: {msg.get('message')}")
                    break

        except Exception as e:
            self._log_output(f"Network client error: {e}\n{traceback.format_exc()}")
        finally:
            self._cleanup_network()
            self.simulation_running = False
            self.root.after(0, lambda: self.start_button.config(state="normal"))
            self.root.after(0, lambda: self.stop_button.config(state="disabled"))

    # ---- GUI move input (blocking helper for network threads) ----

    def _gui_get_move(self, game, label: str) -> Optional[str]:
        """
        Prompt the user for a move via a modal dialog on the main thread.
        Blocks the calling (network) thread until a valid move is submitted.
        Returns None if the network game was cancelled.
        """
        self._net_pending_move = None
        self._net_move_event.clear()

        def _show_dialog():
            dialog = tk.Toplevel(self.root)
            dialog.title(f"Your Move – {label}")
            dialog.geometry("320x180")
            dialog.resizable(False, False)
            dialog.transient(self.root)
            dialog.grab_set()

            ttk.Label(dialog, text=f"{label}", font=("Arial", 12, "bold")).pack(pady=(10, 5))
            ttk.Label(dialog, text=f"Choose your move: {game.valid_actions}").pack(pady=5)

            btn_frame = ttk.Frame(dialog)
            btn_frame.pack(pady=10)

            def submit(action):
                self._net_pending_move = action
                dialog.destroy()
                self._net_move_event.set()

            for action in game.valid_actions:
                ttk.Button(btn_frame, text=action,
                           command=lambda a=action: submit(a)).pack(side="left", padx=8)

            def on_close():
                self._net_pending_move = None
                dialog.destroy()
                self._net_move_event.set()

            dialog.protocol("WM_DELETE_WINDOW", on_close)

        self.root.after(0, _show_dialog)
        self._net_move_event.wait()

        if not self._net_game_active:
            return None
        return self._net_pending_move

    # ------------------------------------------------------------------

    def _log_output(self, message: str):
        """Add a message to the output text area."""
        def update_output():
            try:
                self.output_text.config(state="normal")
                self.output_text.insert(tk.END, message + "\n")
                self.output_text.see(tk.END)  # Auto-scroll to bottom
                self.output_text.config(state="normal")
            except Exception:
                pass
        
        # Schedule UI updates on the main thread
        self.root.after(0, update_output)
    
    def _clear_output(self):
        """Clear the output text area."""
        try:
            self.output_text.config(state="normal")
            self.output_text.delete("1.0", tk.END)
            self.output_text.config(state="normal")
        except Exception:
            pass


def launch_gui():
    """Launch the EvoArena GUI application."""
    if not TKINTER_AVAILABLE:
        print("=" * 70)
        print("ERROR: tkinter is not available in your Python environment")
        print("=" * 70)
        print("\ntkinter is part of the Python standard library but may not be")
        print("installed on your system by default.")
        print("\nTo install tkinter, run one of the following commands:")
        print("\n  On Ubuntu/Debian:")
        print("    sudo apt-get install python3-tk")
        print("\n  On Fedora/RHEL:")
        print("    sudo dnf install python3-tkinter")
        print("\n  On macOS (with Homebrew):")
        print("    brew install python-tk")
        print("\n  On macOS (with MacPorts):")
        print("    sudo port install py311-tkinter  (replace 311 with your Python version)")
        print("\n  On Windows:")
        print("    tkinter should be included with Python. Reinstall Python and")
        print("    make sure to check 'tcl/tk and IDLE' during installation.")
        print("\n" + "=" * 70)
        print("Alternatively, you can use EvoArena in console or batch mode:")
        print("  python main.py          # Interactive console mode")
        print("  python main.py -f file.json  # Batch mode")
        print("=" * 70)
        sys.exit(1)
    
    # Ensure tkinter can capture mouse events
    root = tk.Tk()
    root.wm_attributes("-topmost", False)
    root.focus_force()
    app = EvoArenaGUI(root)
    root.after(200, root.focus_force)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()

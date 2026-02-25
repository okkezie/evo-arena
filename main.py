import sys
import argparse
from engine import GameTheoryEngine
from network import NetworkGameServer, NetworkGameClient
import time
import threading

# Import GUI module (it will handle missing tkinter gracefully)
from gui import launch_gui

def select_strategy(available_strats: list[str], player_label: str = "") -> str:
    """
    Show full list of loaded strategies (system + custom), allow selection by name or number.
    Handles invalid gracefully with default.
    Supports dynamic registry from folders.
    """
    if not available_strats:
        raise ValueError("No strategies loaded")
    
    # Filter out "StaticSequence" from display list to avoid duplication with "M" option
    display_strats = [s for s in available_strats if s != "StaticSequence"]
    
    label = f" for {player_label}" if player_label else ""
    print(f"\nAvailable strategies{label}: {display_strats}")
    # Numbered for ease
    for i, s in enumerate(display_strats, 1):
        print(f"  {i}. {s}")
    print("  M. Manual Move Sequence (enter 'M')")
    
    choice = input(f"Select by name or # (default: {display_strats[0]}): ").strip()
    
    if choice.upper() == 'M':
        return "StaticSequence"
        
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(display_strats):
            return display_strats[idx]
            
    if choice in available_strats:
        return choice
        
    # Fallback
    print(f"Invalid choice '{choice}'. Defaulting to {display_strats[0]}")
    return display_strats[0]


def parse_static_sequence(engine: GameTheoryEngine, game, rounds: int, player_label: str) -> list[str]:
    """Prompt for a comma-separated sequence and return abstract moves."""
    action_map = {action.lower(): action for action in game.valid_actions}
    while True:
        raw = input(
            f"Enter {player_label} move sequence (comma-separated, {rounds} moves): "
        ).strip()
        entries = [entry.strip() for entry in raw.split(',') if entry.strip()]
        if len(entries) != rounds:
            print(f"Sequence must contain exactly {rounds} moves. Try again.")
            continue
        abstract_moves = []
        valid = True
        for move in entries:
            lowered = move.lower()
            if lowered in action_map:
                concrete = action_map[lowered]
            elif move.upper() in ["C", "D"]:
                concrete = engine._abstract_to_concrete(game, move.upper())
            else:
                print(f"Invalid move '{move}'. Valid actions: {game.valid_actions}")
                valid = False
                break
            abstract_moves.append(engine._concrete_to_abstract(game, concrete))
        if valid:
            return abstract_moves

if __name__ == "__main__":
    """
    Console menu for EvoArena.
    - Interactive menu (no args)
    - GUI mode: python main.py --gui (launches graphical interface)
    - Batch: python main.py -f <config.json/yaml> (or 'run -f' via subcommand; bypasses menu)
    - Supports abbrev games, full sims from file.
    """
    # CLI for batch mode and GUI mode
    parser = argparse.ArgumentParser(description="EvoArena: Game Theory Simulator")
    parser.add_argument(
        "-f", "--file", help="Path to batch config (.json/.yaml) for non-interactive run"
    )
    parser.add_argument(
        "--gui", action="store_true", help="Launch the graphical user interface"
    )
    parser.add_argument(
        "--web", action="store_true", help="Launch the web server GUI"
    )
    # Network arguments
    parser.add_argument("--server", action="store_true", help="Start as network game server")
    parser.add_argument("--client", action="store_true", help="Start as network game client")
    parser.add_argument("--host", default="127.0.0.1", help="Host address for network game (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=0, help="Port for network game (default: 0 for server to auto-assign)")
    
    # Optional subcommand for 'run'
    subparsers = parser.add_subparsers(dest="command")
    run_p = subparsers.add_parser("run", help="Non-interactive batch run")
    run_p.add_argument("-f", "--file", required=True, help="Config file")
    args = parser.parse_args()

    # GUI mode
    if args.gui:
        print("=== EvoArena: Launching GUI Mode ===")
        launch_gui()
        sys.exit(0)

    # Web mode
    if args.web:
        from web_server import launch_web
        print("=== EvoArena: Launching Web Mode ===")
        launch_web()
        sys.exit(0)
    
    # Network Game Server Mode
    if args.server:
        print("=== EvoArena: Network Game Server Mode ===")
        engine = GameTheoryEngine()
        
        # Game Setup
        available_games = list(engine.games.keys())
        print(f"Available games: {available_games}")
        game_name = input("Select game (default: PD): ").strip() or "PD"
        if game_name not in available_games:
            print(f"Invalid game '{game_name}'. Defaulting to PD.")
            game_name = "PD"
            
        game = engine.games[game_name]
        print(f"Selected Game: {game_name} - {game.description}")
        
        # Player Type Selection
        print("\nSelect your player type:")
        print("  1 = Human")
        print("  2 = AI")
        player_input = input("Select player type (default: 1): ").strip()
        server_is_ai = player_input == "2"
        server_player_type = "AI" if server_is_ai else "Human"

        available_strats = engine.strategy_names
        strat1_name = None
        strat2_name = None
        
        rounds_input = input(f"Rounds (default: {engine.default_rounds}): ").strip()
        rounds = int(rounds_input) if rounds_input else engine.default_rounds
        
        if server_is_ai:
            strat1_name = select_strategy(available_strats, "P1 (Server AI)")
            if strat1_name == "StaticSequence":
                seq = parse_static_sequence(engine, game, rounds, "P1 (Server AI)")
                strat1_args = {"sequence": seq}
            else:
                strat1_args = {}
        else:
            strat1_args = {}

        # Start Server
        server = NetworkGameServer(host=args.host, port=args.port)
        server.start()
        print(f"\nShare these details with the client:")
        print(f"Host: {server.host}")
        print(f"Port: {server.port}")
        print(f"Session ID: {server.session_id}")
        
        server.wait_for_client()
        
        # Handshake
        print("\nPerforming handshake...")
        # Send game config
        config = {
            "type": "CONFIG",
            "game_name": game_name,
            "rounds": rounds,
            "strat1_name": strat1_name,
            "strat1_args": strat1_args,
            "server_player_type": server_player_type,
            "available_strats": available_strats,
            "valid_actions": game.valid_actions
        }
        server.send_message(config)
        
        # Wait for READY + client strategy (if any)
        msg = server.receive_message()
        if not msg or msg.get("type") != "READY":
            print("Client handshake failed or rejected config.")
            server.close()
            sys.exit(1)
        
        strat2_name = msg.get("strat2_name")
        strat2_args = msg.get("strat2_args") or {}
        client_player_type = msg.get("client_player_type", "Human")
        if client_player_type == "AI" and not strat2_name:
            print("Client did not provide an AI strategy for P2.")
            server.close()
            sys.exit(1)
        
        if client_player_type == "AI":
            print(f"Client ready. Opponent is playing as AI ({strat2_name}).")
        else:
            print(f"Client ready. Opponent is playing as Human.")

        
        # Game Loop Hooks
        def get_server_move(game_instance, player_label):
            # If server is human (mode 1 or 2), get input
            # If server is AI (mode 0), engine handles it, this won't be called for P1
            # But wait, engine calls get_p1_move for mode 1 & 2.
            # For mode 0, engine uses strategy directly.
            return engine._get_human_move(game_instance, player_label)

        def get_client_move(game_instance, player_label):
            # Request move from client
            server.send_message({"type": "REQUEST_MOVE"})
            resp = server.receive_message()
            if resp and resp.get("type") == "MOVE":
                return resp["move"]
            raise ConnectionError("Failed to get move from client")

        def on_round_result(result):
            # Send result to client
            server.send_message({
                "type": "ROUND_RESULT",
                "result": result
            })

        try:
            # Server is always P1 (or controls P1 AI)
            # Client is always P2 (or controls P2 AI)
            
            # Engine play_game expects:
            # mode 0: AI vs AI. Engine calls strat1.decide and strat2.decide. 
            #   BUT strat2 is on client? No, for mode 0 "Client will be P2 AI" usually means client *sees* it? 
            #   Or client *runs* it?
            #   If Client runs P2 AI, then Server acts as if P2 is "Human" (remote input).
            #   So we should treat P2 as "Human" input provider from engine perspective, 
            #   even if it's an AI on the other end.
            #   BUT engine mode 0 logic uses local strat instances.
            #   Let's adjust:
            #   If mode 0 (AI vs AI): Server runs P1 AI. Client runs P2 AI? 
            #   The prompt says "human to human or human to AI or even AI to AI".
            #   If AI vs AI over network: Server P1 AI, Client P2 AI.
            #   Engine mode 0 expects both strats local.
            #   We can trick engine by using mode 2 (Human vs Human) logic where "Human" inputs come from AI strats?
            #   Or we can use mode 1 (Server Human vs Client AI)?
            #   Actually, for network flexibility, it's best to treat remote player as "External Input" (like Human).
            #   So Server runs engine in Mode 2 (Human vs Human) effectively?
            #   - Server P1: Local Input (Human or AI wrapper)
            #   - Client P2: Remote Input
            
            # Let's refine based on user selection:
            # User selected "Mode 0: AI vs AI".
            # Server P1 is AI. Server engine can run it.
            # Client P2 is AI. Client should run it and send moves.
            # So for Server Engine, P2 is "External".
            # Engine Mode 0 requires local Strat2.
            # Engine Mode 1 requires local Strat2 (AI) and P1 Human.
            # Engine Mode 2 requires both Human (External).
            
            # Solution: Always run Engine in Mode 2 (Human vs Human) for network, 
            # and wrap local AI logic in the input function if needed.
            
            # Re-mapping modes for Engine execution:
            engine_mode = 2 
            
            # Wrappers for inputs
            def p1_input_handler(g, l):
                if mode == 0: # Server is AI
                    # We need to manually run strat1 logic here?
                    # Or better: use Engine's internal helpers if we could.
                    # Simplified: Instantiate strat1 here and use it.
                    s1 = engine._get_strategy(strat1_name)
                    # We need history. Engine doesn't pass history to get_human_move easily.
                    # Engine's play_game keeps history internal. 
                    # This is tricky with current engine design.
                    
                    # Alternative: Use Engine Mode 1 (P1 Human, P2 AI) if Server=Human, Client=AI.
                    # But Client=AI means Client computes move. Server sees it as "Input".
                    # So Server Engine sees P2 as "Human" (External).
                    
                    # If Server=AI (Mode 0), Server Engine sees P1 as AI.
                    # If Client=AI (Mode 0), Server Engine sees P2 as "Human" (External).
                    # There is no Engine Mode "P1 AI, P2 Human".
                    
                    # Let's stick to Engine Mode 2 (All External) for simplicity and maximum flexibility.
                    # We will manage AI logic in the input handlers if needed.
                    # We need to track history for our local AIs.
                    pass 
                return engine._get_human_move(g, l)

            # To properly support AI vs AI with Engine Mode 2, we need history.
            # Engine's get_p1_move(game, label) doesn't pass history.
            # We might need to track our own history in the closure.
            
            p1_history_abstract = []
            p2_history_abstract = []
            
            strat1_instance = engine._get_strategy(strat1_name, **(strat1_args or {})) if strat1_name else None
            strat2_instance = engine._get_strategy(strat2_name, **(strat2_args or {})) if strat2_name else None # Not used on server if client runs it
            
            # But wait, if mode == 0, we said "Client will be P2 AI". 
            # If we run Engine Mode 2, Server asks for P1 and P2.
            
            def server_side_p1(g, l):
                if server_is_ai: # Server AI
                    # Decide based on P2's history
                    abs_move = strat1_instance.decide(p2_history_abstract)
                    return engine._abstract_to_concrete(g, abs_move)
                return engine._get_human_move(g, l)

            def server_side_p2(g, l):
                # Always get from client
                move = get_client_move(g, l)
                return move

            # We need to update history for AI
            def result_handler(res):
                # Update histories for next round
                p1_m = res['p1_move']
                p2_m = res['p2_move']
                if server_is_ai:
                    p1_history_abstract.append(engine._concrete_to_abstract(game, p1_m))
                if client_player_type == "AI":
                    p2_history_abstract.append(engine._concrete_to_abstract(game, p2_m))
                
                on_round_result(res)

            print(f"\nStarting Network Game ({game_name})...")
            
            p1_label = f"AI1 ({strat1_name})" if server_is_ai else "Human (P1)"
            p2_label = f"AI2 ({strat2_name})" if client_player_type == "AI" else "Human (P2)"
            
            final_result = engine.play_game(
                game_name=game_name,
                mode=2, # Always use Multi-Human mode to allow external control for P2
                rounds=rounds,
                get_p1_move=server_side_p1,
                get_p2_move=server_side_p2,
                on_round_result=result_handler,
                p1_label=p1_label,
                p2_label=p2_label
            )
            
            server.send_message({"type": "GAME_OVER", "scores": final_result["scores"]})
            p1_score, p2_score = final_result["scores"]
            if p1_score > p2_score:
                print("\nGame Over. You won!")
            elif p1_score < p2_score:
                print("\nGame Over. You lost!")
            else:
                print("\nGame Over. It's a draw!")
            
        except Exception as e:
            print(f"Game error: {e}")
            server.send_message({"type": "ERROR", "message": str(e)})
        finally:
            server.close()
        sys.exit(0)

    # Network Game Client Mode
    if args.client:
        print("=== EvoArena: Network Game Client Mode ===")
        host = args.host
        port = args.port
        if port == 0:
            port = int(input("Enter server port: ").strip())
            
        client = NetworkGameClient()
        client.connect(host, port)
        if not client.connected:
            sys.exit(1)
            
        # Handshake
        print("Waiting for game config...")
        config = client.receive_message()
        if not config or config.get("type") != "CONFIG":
            print("Invalid server handshake.")
            client.close()
            sys.exit(1)
            
        print(f"\nJoined Game: {config['game_name']}")
        print(f"Rounds: {config['rounds']}")
        server_player_type = config.get("server_player_type", "Human")
        
        if server_player_type == "AI":
            strat1_name = config.get("strat1_name", "Unknown")
            print(f"Opponent is playing as AI ({strat1_name}).")
        else:
            print(f"Opponent is playing as Human.")

        
        # Player type selection
        print("\nSelect your player type:")
        print("  1 = Human")
        print("  2 = AI")
        player_input = input("Select player type (default: 1): ").strip()
        client_is_ai = player_input == "2"
        client_player_type = "AI" if client_is_ai else "Human"
        
        available_strats = config.get("available_strats") or []
        engine = GameTheoryEngine() # For utils and strats
        game = engine.games[config['game_name']]
        
        strat2_instance = None
        p1_history_abstract = []
        p2_history_abstract = []
        strat2_name = None
        strat2_args = {}
        
        if client_is_ai:
            if not available_strats:
                print("Error: No strategy list provided by server.")
                client.close()
                sys.exit(1)
            strat2_name = select_strategy(available_strats, "P2 (Client AI)")
            if strat2_name == "StaticSequence":
                seq = parse_static_sequence(engine, game, config['rounds'], "P2 (Client AI)")
                strat2_args = {"sequence": seq}
                
            print(f"You are playing as AI: {strat2_name}")
            strat2_instance = engine._get_strategy(strat2_name, **strat2_args)
        else:
            print("You are playing as Human (P2)")

        client.send_message({
            "type": "READY",
            "strat2_name": strat2_name,
            "strat2_args": strat2_args,
            "client_player_type": client_player_type
        })
        print("Game started!")
        
        try:
            while True:
                msg = client.receive_message()
                if not msg:
                    break
                    
                msg_type = msg.get("type")
                
                if msg_type == "REQUEST_MOVE":
                    move = None
                    if strat2_instance:
                        # AI Move
                        abs_move = strat2_instance.decide(p1_history_abstract)
                        move = engine._abstract_to_concrete(game, abs_move)
                        print(f"AI ({strat2_name}) plays: {move}")
                    else:
                        # Human Move
                        move = engine._get_human_move(game, "2 (You)")
                    
                    client.send_message({"type": "MOVE", "move": move})
                    
                elif msg_type == "ROUND_RESULT":
                    res = msg["result"]
                    p1_m = res['p1_move']
                    p2_m = res['p2_move']
                    
                    # Update history for AI
                    if strat2_instance:
                        p1_history_abstract.append(engine._concrete_to_abstract(game, p1_m))
                        p2_history_abstract.append(engine._concrete_to_abstract(game, p2_m))
                        
                    print(f"Round {res['round']}: P1={p1_m}, P2={p2_m} | Scores={res['scores']}")
                    
                elif msg_type == "GAME_OVER":
                    scores = msg.get("scores")
                    if scores and len(scores) == 2:
                        p1_score, p2_score = scores
                        if p2_score > p1_score:
                            print("Game Over. You won!")
                        elif p2_score < p1_score:
                            print("Game Over. You lost!")
                        else:
                            print("Game Over. It's a draw!")
                    else:
                        print("Game Over!")
                    break
                elif msg_type == "ERROR":
                    print(f"Server Error: {msg.get('message')}")
                    break
                    
        except KeyboardInterrupt:
            print("\nDisconnected.")
        finally:
            client.close()
        sys.exit(0)

    # Batch if --file given (CLI or sub), else interactive menu
    if args.file or (hasattr(args, "command") and args.command == "run" and args.file):
        file_path = args.file
        print(f"=== EvoArena Batch Mode: {file_path} ===")
        engine = GameTheoryEngine()
        engine.run_from_config(file_path)
        sys.exit(0)  # bypass interactive menu
    else:
        # Fallback to original interactive menu
        print("=== EvoArena: Game Theory Simulator (Interactive) ===")
        engine = GameTheoryEngine()

    # Game selection (extensible via config.json; now supports PD, Hawk-Dove, Stag Hunt)
    # Accepts full name, initials/abbrev (case-insensitive, e.g., pd/HD/sh/stag hunt)
    available_games = list(engine.games.keys())
    print(f"Available games: {available_games}")
    game_name = input(f"Select game (default: PD): ").strip() or "PD"

    # Abbrev mapping for convenience (common initials/full variants)
    game_abbrev = {
        # PD
        "pd": "PD", "prisoners": "PD", "prisonersdilemma": "PD",
        # Hawk-Dove
        "hd": "HawkDove", "hawkdove": "HawkDove", "hawk": "HawkDove", "dove": "HawkDove",
        # Stag Hunt
        "sh": "StagHunt", "stag": "StagHunt", "staghunt": "StagHunt", "stag hunt": "StagHunt",
        "stag-hunt": "StagHunt", "hare": "StagHunt",
    }
    # Normalize input (lower, no spaces/punct)
    norm = game_name.lower().replace(" ", "").replace("-", "").replace("_", "").replace("'", "")
    if norm in game_abbrev:
        game_name = game_abbrev[norm]
        print(f"Resolved abbreviation to: {game_name}")
    if game_name not in available_games:
        print(f"Invalid game '{game_name}'. Defaulting to PD.")
        game_name = "PD"

    # Print game description (one-line overview)
    game = engine.games[game_name]
    print(f"\nSelected Game: {game_name} - {game.description}")

    # Simulation type selection
    print("\nSimulation Types:")
    print("  0 = Basic Game (human vs AI, multi-human; original modes)")
    print("  1 = Single Repeated Match (AI vs AI, defaults 100 rounds)")
    print("  2 = Round-Robin Tournament (all strats vs all, ranked)")
    print("  3 = Evolutionary Simulation (DEAP GA, pop evolution)")
    sim_input = input("Select sim type (default: 0): ").strip()
    try:
        sim_type = int(sim_input) if sim_input else 0
    except ValueError:
        print("Invalid sim type. Defaulting to 0 (basic).")
        sim_type = 0

    available_strats = engine.strategy_names
    print(f"\nAvailable strategies: {available_strats}")

    # Common error handling
    try:
        if sim_type == 0:
            # Original basic modes (human/AI)
            print("\nBasic Modes (for humans):")
            print("  0 = Auto (AI vs AI)")
            print("  1 = Single (human vs AI)")
            print("  2 = Multi (human vs human)")
            mode_input = input("Select basic mode (default: 0): ").strip()
            mode = int(mode_input) if mode_input else 0

            # Strategy selection for AI players (from full dynamic registry: system/ + custom/)
            # Use helper for name/number pick
            strat1_name = None
            strat2_name = None
            strat1_args = {}
            strat2_args = {}

            if mode == 0:  # auto AI vs AI
                strat1_name = select_strategy(available_strats, "P1")
                if strat1_name == "StaticSequence":
                    strat1_args = {"sequence": parse_static_sequence(engine, game, rounds, "P1")}
                
                strat2_name = select_strategy(available_strats, "P2")
                if strat2_name == "StaticSequence":
                    strat2_args = {"sequence": parse_static_sequence(engine, game, rounds, "P2")}
                    
            elif mode == 1:  # human P1 vs AI P2
                strat2_name = select_strategy(available_strats, "AI P2")
                if strat2_name == "StaticSequence":
                    strat2_args = {"sequence": parse_static_sequence(engine, game, rounds, "AI P2")}
            # mode 2: humans only

            # Validate (redundant with helper but kept)
            for strat in [s for s in [strat1_name, strat2_name] if s and s != "StaticSequence"]:
                if strat not in available_strats:
                    print(f"Invalid strategy: {strat}. Available: {available_strats}")
                    sys.exit(1)

            # Rounds
            rounds_input = input(f"Rounds (default: {engine.default_rounds}): ").strip()
            rounds = int(rounds_input) if rounds_input else None

            # Run
            print("\nStarting basic game...")
            result = engine.play_game(
                game_name=game_name,
                mode=mode,
                strat1_name=strat1_name,
                strat2_name=strat2_name,
                rounds=rounds,
                strat1_args=strat1_args,
                strat2_args=strat2_args
            )
            print(f"\nGame completed. Final result: {result}")

        elif sim_type == 1:
            # Repeated match (AI vs AI from full registry)
            strat1_name = select_strategy(available_strats, "P1")
            strat2_name = select_strategy(available_strats, "P2")
            # Validate (redundant with helper)
            for strat in [strat1_name, strat2_name]:
                if strat not in available_strats:
                    print(f"Invalid: {strat}")
                    sys.exit(1)
            rounds_in = input("Rounds (default: 100): ").strip()
            rounds = int(rounds_in) if rounds_in else 100
            noise_in = input("Noise prob (0-0.2, default 0): ").strip()
            noise = float(noise_in) if noise_in else 0.0
            print("\nStarting repeated match...")
            engine.repeated_match(game_name, strat1_name, strat2_name, rounds, noise)

        elif sim_type == 2:
            # Round-robin
            rounds_m_in = input("Rounds per match (default: 100): ").strip()
            rounds_per_match = int(rounds_m_in) if rounds_m_in else 100
            repeats_in = input("Repeats for averaging (default: 1): ").strip()
            repeats = int(repeats_in) if repeats_in else 1
            noise_in = input("Noise (0-0.2, default 0): ").strip()
            noise = float(noise_in) if noise_in else 0.0
            print("\nStarting tournament...")
            engine.round_robin_tournament(game_name, rounds_per_match, repeats, noise)

        elif sim_type == 3:
            # Evo sim
            pop_in = input("Population size (50-150, default: 100): ").strip()
            pop_size = int(pop_in) if pop_in else 100
            gens_in = input("Generations (20-50, default: 30): ").strip()
            generations = int(gens_in) if gens_in else 30
            rounds_m_in = input("Rounds per match in fitness (default: 50): ").strip()
            rounds_per_match = int(rounds_m_in) if rounds_m_in else 50
            noise_in = input("Noise (0-0.2, default 0): ").strip()
            noise = float(noise_in) if noise_in else 0.0
            plot_in = input("Show frequency plot? (y/n, default y): ").strip().lower()
            plot = plot_in != "n"
            print("\nStarting evolution (may take a minute)...")
            engine.evolutionary_simulation(game_name, pop_size, generations, rounds_per_match, noise, plot)

        else:
            print("Invalid sim type.")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\nSimulation interrupted by user.")
    except Exception as e:
        print(f"\nError: {e} (check params, e.g., noise<=0.2, strats valid)")
        sys.exit(1)

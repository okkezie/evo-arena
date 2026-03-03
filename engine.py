import json
import random
import yaml
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional, Callable
from games import Game
from strategies import STRATEGY_REGISTRY, Strategy

# For advanced simulations (DEAP/numpy/matplotlib): lazily imported inside evolutionary_simulation()
# to avoid import errors on minimal envs (see requirements.txt + venv).

# Shared game abbrev map (used in menu/parser for initials/full names)
GAME_ABBREV_MAP = {
    # PD
    "pd": "PD", "prisoners": "PD", "prisonersdilemma": "PD",
    # Hawk-Dove
    "hd": "HawkDove", "hawkdove": "HawkDove", "hawk": "HawkDove", "dove": "HawkDove",
    # Stag Hunt
    "sh": "StagHunt", "stag": "StagHunt", "staghunt": "StagHunt", "stag hunt": "StagHunt",
    "stag-hunt": "StagHunt", "hare": "StagHunt",
}

class GameTheoryEngine:
    """
    Config-driven engine for game theory simulations.
    Supports auto (AI vs AI), single (human vs AI), multi (human vs human) modes.
    """
    def __init__(self, config_path: str = 'config.json'):
        """Load config, initialize games from Game.from_config, strategies list."""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        # Create game instances
        self.games: Dict[str, Game] = {}
        for name, data in self.config['games'].items():
            self.games[name] = Game.from_config(data)
        # Strategy names from dynamic registry (system/ + custom/ folders)
        # Overrides config['strategies'] for full auto-loaded list
        self.strategy_names: List[str] = sorted(STRATEGY_REGISTRY.keys())
        self.default_rounds: int = self.config.get('default_rounds', 10)

    def _get_strategy(self, name: str, **kwargs) -> Strategy:
        """Instantiate strategy from registry."""
        if name == "StaticSequence":
            # Special case for static sequence: requires args
            from strategies.system.built_in import StaticSequence
            return StaticSequence(**kwargs)
            
        if name not in STRATEGY_REGISTRY:
            raise ValueError(f"Unknown strategy: {name}. Available: {list(STRATEGY_REGISTRY.keys())}")
        return STRATEGY_REGISTRY[name]()

    def _get_human_move(self, game: Game, player: str) -> str:
        """Get validated move from human input via console.
        Uses game's concrete valid_actions (e.g., ['Dove', 'Hawk']) for prompt.
        """
        while True:
            move = input(f"Player {player}'s move {game.valid_actions}: ").strip().capitalize()
            try:
                game.validate_move(move)
                return move
            except ValueError as e:
                print(f"Error: {e}. Try again.")

    def _noisy_decide(self, strat: Strategy, opp_history: List[str], noise: float = 0.0) -> str:
        """
        Get strategy's move with optional noise (0-0.2 prob to flip to other action).
        Returns abstract 'C' (coop-like) or 'D' (defect-like) for strategy semantics.
        (Concrete labels handled separately for display/payoffs.)
        """
        if not 0 <= noise <= 0.2:
            raise ValueError("Noise must be in [0, 0.2] for realistic error rates.")
        # Strategies always decide in abstract ('C'/'D')
        move = strat.decide(opp_history)
        if noise > 0 and random.random() < noise:
            # Flip abstract label (binary semantic, independent of concrete game labels)
            return 'D' if move == 'C' else 'C'
        return move

    def _abstract_to_concrete(self, game: Game, abstract_move: str) -> str:
        """
        Map internal abstract move ('C'=coop-like, 'D'=defect-like) to game's concrete label.
        Assumes valid_actions[0]=coop semantic, [1]=defect (true for PD, HD=Dove/Hawk, SH=Stag/Hare).
        Enables strategies to work unchanged on any 2x2 game.
        """
        if abstract_move == 'C':
            return game.valid_actions[0]
        elif abstract_move == 'D':
            return game.valid_actions[1]
        raise ValueError(f"Invalid abstract move: {abstract_move}")

    def _concrete_to_abstract(self, game: Game, concrete_move: str) -> str:
        """
        Reverse: concrete move (e.g., 'Hawk') to abstract ('D') for opp_history passed to strats.
        Keeps strategy logic (e.g., TitForTat mirrors 'D') semantic, not label-specific.
        """
        if concrete_move == game.valid_actions[0]:
            return 'C'
        elif concrete_move == game.valid_actions[1]:
            return 'D'
        raise ValueError(f"Invalid concrete move: {concrete_move} for game actions {game.valid_actions}")

    def _play_match(
        self,
        strat1_name: str,
        strat2_name: str,
        game_name: str = "PD",
        rounds: int = 100,
        noise: float = 0.0,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        Private helper: AI vs AI match (reuses decision logic from play_game).
        Supports noise, verbose toggle (for tournament/evo speed), returns scores/moves.
        """
        if game_name not in self.games:
            raise ValueError(f"Unknown game: {game_name}")
        if strat1_name not in self.strategy_names or strat2_name not in self.strategy_names:
            raise ValueError(f"Strats must be from: {self.strategy_names}")

        game = self.games[game_name]
        strat1 = self._get_strategy(strat1_name)
        strat2 = self._get_strategy(strat2_name)

        # Concrete moves (game-specific labels e.g., 'Hawk', 'Stag') for payoffs/validate/output
        p1_moves: List[str] = []
        p2_moves: List[str] = []
        # Abstract opp histories ('C'=coop-like, 'D'=defect-like) for strats (unchanged logic)
        # Ensures TitForTat/Grim etc. work on any game via semantic mapping
        p1_opp_history_abstract: List[str] = []  # P2's abstracts seen by strat1
        p2_opp_history_abstract: List[str] = []  # P1's abstracts seen by strat2
        p1_score = 0
        p2_score = 0
        move_history: List[Tuple[str, str]] = []  # concrete tuples

        if verbose:
            print(f"\n=== Match: {strat1_name} vs {strat2_name} | Rounds: {rounds} | Noise: {noise} | Game: {game_name} ===")
            print(game.description)  # one-line game desc

        for round_num in range(1, rounds + 1):
            # Noisy decisions in abstract ('C'/'D' semantic)
            abstract_p1 = self._noisy_decide(strat1, p1_opp_history_abstract, noise)
            p1_move = self._abstract_to_concrete(game, abstract_p1)  # e.g., 'Hawk'
            abstract_p2 = self._noisy_decide(strat2, p2_opp_history_abstract, noise)
            p2_move = self._abstract_to_concrete(game, abstract_p2)  # e.g., 'Dove'

            # Update concrete for record/output
            p1_moves.append(p1_move)
            p2_moves.append(p2_move)
            move_history.append((p1_move, p2_move))

            # Payoffs use concrete labels (from config)
            payoff = game.get_payoff(p1_move, p2_move)
            p1_score += payoff[0]
            p2_score += payoff[1]

            # Update abstract opp histories for next strat decides (semantic only)
            p1_opp_history_abstract.append(abstract_p2)  # P1 sees P2's abstract
            p2_opp_history_abstract.append(abstract_p1)  # P2 sees P1's abstract

            if verbose:
                print(f"Round {round_num}: P1={p1_move}({strat1_name}), P2={p2_move}({strat2_name}) | "
                      f"Payoffs=({payoff[0]}, {payoff[1]}) | Scores=(P1:{p1_score}, P2:{p2_score})")

        if verbose:
            print(f"\n=== Match Over === Final: {strat1_name}={p1_score}, {strat2_name}={p2_score}")

        score_history: List[Tuple[int, int]] = []
        running_p1 = 0
        running_p2 = 0
        for p1_move, p2_move in move_history:
            payoff = game.get_payoff(p1_move, p2_move)
            running_p1 += payoff[0]
            running_p2 += payoff[1]
            score_history.append((running_p1, running_p2))

        return {
            "scores": (p1_score, p2_score),
            "moves": move_history,
            "score_history": score_history,
            "strats": (strat1_name, strat2_name),
            "rounds": rounds,
            "noise": noise
        }

    def play_game(
        self,
        game_name: str,
        mode: int,
        strat1_name: Optional[str] = None,
        strat2_name: Optional[str] = None,
        rounds: Optional[int] = None,
        get_p1_move: Optional[Callable[[Game, str], str]] = None,
        get_p2_move: Optional[Callable[[Game, str], str]] = None,
        on_round_result: Optional[Callable[[Dict[str, Any]], None]] = None,
        strat1_args: Optional[Dict[str, Any]] = None,
        strat2_args: Optional[Dict[str, Any]] = None,
        p1_label: Optional[str] = None,
        p2_label: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run a game session.
        - mode 0: auto AI vs AI (requires both strats)
        - mode 1: single human P1 vs AI P2 (requires strat2_name)
        - mode 2: multi human vs human (no strats)
        Returns dict with final scores and move history.
        """
        if rounds is None:
            rounds = self.default_rounds
        if game_name not in self.games:
            raise ValueError(f"Unknown game: {game_name}")

        game = self.games[game_name]

        # Use default human input if not provided
        if get_p1_move is None:
            get_p1_move = self._get_human_move
        if get_p2_move is None:
            get_p2_move = self._get_human_move

        # Load AI strategies if needed for the mode
        # - P1 AI only in auto (mode 0)
        # - P2 AI in auto (0) and single (1)
        strat1 = self._get_strategy(strat1_name, **(strat1_args or {})) if strat1_name and mode == 0 else None
        strat2 = self._get_strategy(strat2_name, **(strat2_args or {})) if strat2_name and mode in (0, 1) else None

        # Validation for required strategies per mode
        # mode 0: auto AI vs AI - both strats required
        if mode == 0 and (not strat1_name or not strat2_name):
            raise ValueError("Auto mode requires both strat1_name and strat2_name")
        # mode 1: single human P1 vs AI P2 - strat2 required
        if mode == 1 and not strat2_name:
            raise ValueError("Single mode requires strat2_name")
        # mode 2: multi human vs human - no strats needed
        if mode not in [0, 1, 2]:
            raise ValueError("Mode must be 0 (auto), 1 (single), 2 (multi)")

        # Print game description (for PD/HD/SH)
        print(f"\n=== Starting {game_name} | Mode: {mode} | Rounds: {rounds} ===")
        print(game.description)

        # For AI players: use abstract histories ('C' coop, 'D' defect semantic) so strats unchanged
        # Concrete moves/labels (e.g., 'Hawk') for payoff/validate/print/human input
        # Histories concrete only for record (p1_moves etc.); mapping ensures compatibility
        p1_moves: List[str] = []  # concrete
        p2_moves: List[str] = []  # concrete
        p1_opp_history_abstract: List[str] = []  # for strat1
        p2_opp_history_abstract: List[str] = []  # for strat2
        p1_score = 0
        p2_score = 0
        move_history: List[Tuple[str, str]] = []

        if p1_label and p2_label:
            print(f"{p1_label} vs {p2_label}")
        elif mode == 0:
            print(f"AI1: {strat1_name} vs AI2: {strat2_name}")
        elif mode == 1:
            print(f"Human (P1) vs AI: {strat2_name}")
        else:
            print("Human (P1) vs Human (P2)")

        for round_num in range(1, rounds + 1):
            # Determine moves based on mode
            if mode == 0:  # auto AI vs AI - abstract for strats
                abstract_p1 = strat1.decide(p2_opp_history_abstract)  # P1 sees P2 abstract
                p1_move = self._abstract_to_concrete(game, abstract_p1)
                abstract_p2 = strat2.decide(p1_opp_history_abstract)
                p2_move = self._abstract_to_concrete(game, abstract_p2)
            elif mode == 1:  # human P1 (concrete) vs AI P2 (abstract)
                p1_move = get_p1_move(game, "1")  # concrete
                abstract_p1 = self._concrete_to_abstract(game, p1_move)
                abstract_p2 = strat2.decide(p1_opp_history_abstract)
                p2_move = self._abstract_to_concrete(game, abstract_p2)
            elif mode == 2:  # multi human - concrete only
                p1_move = get_p1_move(game, "1")
                p2_move = get_p2_move(game, "2")
                # Abstract not needed for humans

            # Record concrete moves
            p1_moves.append(p1_move)
            p2_moves.append(p2_move)
            move_history.append((p1_move, p2_move))

            # Update abstract opp histories for AI strats (semantic)
            if mode in (0, 1):  # P1 AI?
                p2_opp_history_abstract.append(self._concrete_to_abstract(game, p2_move))
            if mode in (0, 1):  # P2 AI
                p1_opp_history_abstract.append(self._concrete_to_abstract(game, p1_move))

            # Get payoffs (concrete) and update scores
            payoff = game.get_payoff(p1_move, p2_move)
            p1_score += payoff[0]
            p2_score += payoff[1]

            # Print turn result (concrete labels)
            if on_round_result:
                on_round_result({
                    "round": round_num,
                    "p1_move": p1_move,
                    "p2_move": p2_move,
                    "payoff": payoff,
                    "scores": (p1_score, p2_score)
                })
            print(f"Round {round_num}: P1={p1_move}, P2={p2_move} | Payoffs=({payoff[0]}, {payoff[1]}) | Scores=(P1:{p1_score}, P2:{p2_score})")

        print(f"\n=== Game Over === Final Scores: P1={p1_score}, P2={p2_score}")

        score_history: List[Tuple[int, int]] = []
        running_p1 = 0
        running_p2 = 0
        for p1_move, p2_move in move_history:
            payoff = game.get_payoff(p1_move, p2_move)
            running_p1 += payoff[0]
            running_p2 += payoff[1]
            score_history.append((running_p1, running_p2))

        return {'scores': (p1_score, p2_score), 'moves': move_history, 'score_history': score_history}

    def play_game_from_moves(
        self,
        game_name: str,
        mode: int,
        strat1_name: Optional[str] = None,
        strat2_name: Optional[str] = None,
        rounds: Optional[int] = None,
        p1_moves: Optional[List[str]] = None,
        p2_moves: Optional[List[str]] = None,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        Run a basic game with pre-supplied human moves (for web/non-interactive usage).
        - mode 0: auto AI vs AI (delegates to play_game)
        - mode 1: human P1 moves list vs AI P2
        - mode 2: human P1/P2 moves lists
        """
        if mode == 0:
            return self.play_game(game_name, mode, strat1_name, strat2_name, rounds)

        if game_name not in self.games:
            raise ValueError(f"Unknown game: {game_name}")

        game = self.games[game_name]
        action_map = {action.lower(): action for action in game.valid_actions}

        def normalize_moves(moves: Optional[List[str]], label: str) -> List[str]:
            if not moves:
                raise ValueError(f"{label} moves are required for mode {mode}")
            normalized: List[str] = []
            for move in moves:
                key = str(move).strip().lower()
                if key not in action_map:
                    raise ValueError(f"Invalid move '{move}'. Valid actions: {game.valid_actions}")
                normalized.append(action_map[key])
            return normalized

        p1_list = normalize_moves(p1_moves, "P1") if mode in (1, 2) else []
        p2_list = normalize_moves(p2_moves, "P2") if mode == 2 else []

        if rounds is None:
            if mode == 1:
                rounds = len(p1_list)
            else:
                rounds = len(p1_list)
        if mode == 1 and len(p1_list) != rounds:
            # If moves provided are fewer than rounds, we can't complete the full game
            # But for sequential play we might want partial results?
            # For now keep strict validation for this method
            pass
            
        if mode == 1 and len(p1_list) != rounds:
             raise ValueError("P1 moves length must match rounds for mode 1")
        if mode == 2 and (len(p1_list) != rounds or len(p2_list) != rounds):
            raise ValueError("P1 and P2 moves length must match rounds for mode 2")

        # Load AI strategy for mode 1
        strat2 = self._get_strategy(strat2_name) if mode == 1 and strat2_name else None
        if mode == 1 and not strat2:
            raise ValueError("Mode 1 requires strat2_name for AI")

        if verbose:
            print(f"\n=== Starting {game_name} | Mode: {mode} | Rounds: {rounds} ===")
            print(game.description)

        p1_moves_concrete: List[str] = []
        p2_moves_concrete: List[str] = []
        p1_opp_history_abstract: List[str] = []
        p2_opp_history_abstract: List[str] = []
        p1_score = 0
        p2_score = 0
        move_history: List[Tuple[str, str]] = []

        if verbose:
            if mode == 1:
                print(f"Human (P1) vs AI: {strat2_name}")
            else:
                print("Human (P1) vs Human (P2)")

        for round_num in range(1, rounds + 1):
            if mode == 1:
                p1_move = p1_list[round_num - 1]
                abstract_p1 = self._concrete_to_abstract(game, p1_move)
                abstract_p2 = strat2.decide(p1_opp_history_abstract)
                p2_move = self._abstract_to_concrete(game, abstract_p2)
            else:
                p1_move = p1_list[round_num - 1]
                p2_move = p2_list[round_num - 1]

            p1_moves_concrete.append(p1_move)
            p2_moves_concrete.append(p2_move)
            move_history.append((p1_move, p2_move))

            if mode == 1:
                p2_opp_history_abstract.append(self._concrete_to_abstract(game, p2_move))
                p1_opp_history_abstract.append(self._concrete_to_abstract(game, p1_move))

            payoff = game.get_payoff(p1_move, p2_move)
            p1_score += payoff[0]
            p2_score += payoff[1]

            if verbose:
                print(
                    f"Round {round_num}: P1={p1_move}, P2={p2_move} | "
                    f"Payoffs=({payoff[0]}, {payoff[1]}) | Scores=(P1:{p1_score}, P2:{p2_score})"
                )

        if verbose:
            print(f"\n=== Game Over === Final Scores: P1={p1_score}, P2={p2_score}")

        score_history: List[Tuple[int, int]] = []
        running_p1 = 0
        running_p2 = 0
        for p1_move, p2_move in move_history:
            payoff = game.get_payoff(p1_move, p2_move)
            running_p1 += payoff[0]
            running_p2 += payoff[1]
            score_history.append((running_p1, running_p2))

        return {"scores": (p1_score, p2_score), "moves": move_history, "score_history": score_history}

    def play_game_step(
        self,
        game_name: str,
        mode: int,
        p1_move: Optional[str],
        p2_move: Optional[str],
        strat2_name: Optional[str],
        history: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Play a single step of a game (sequential play).
        - Takes current history (moves, scores, abstract_histories).
        - Returns updated history and round result.
        """
        if game_name not in self.games:
            raise ValueError(f"Unknown game: {game_name}")
        
        game = self.games[game_name]
        
        # Initialize history if empty
        if not history:
            history = {
                "moves": [],
                "scores": [0, 0],
                "score_history": [],
                "p1_opp_history_abstract": [],
                "p2_opp_history_abstract": [],
                "round": 0
            }

        # Determine moves
        p1_move_concrete = None
        p2_move_concrete = None
        
        if mode == 1: # Human vs AI
             if not p1_move:
                 raise ValueError("P1 move required for mode 1")
             
             # Validate human move
             game.validate_move(p1_move)
             p1_move_concrete = p1_move
             
             # AI move
             strat2 = self._get_strategy(strat2_name)
             # AI decides based on P1's history (which is p1_opp_history_abstract from AI perspective)
             # Wait, strat2 decides based on what IT has seen (p2_opp_history_abstract)
             # p2_opp_history_abstract contains P1's past moves in abstract form
             abstract_p2 = strat2.decide(history["p1_opp_history_abstract"])
             p2_move_concrete = self._abstract_to_concrete(game, abstract_p2)

        elif mode == 2: # Human vs Human
             if not p1_move or not p2_move:
                 raise ValueError("P1 and P2 moves required for mode 2")
             game.validate_move(p1_move)
             game.validate_move(p2_move)
             p1_move_concrete = p1_move
             p2_move_concrete = p2_move
        
        else:
            raise ValueError("Step play only supported for modes 1 and 2")

        # Calculate payoffs
        payoff = game.get_payoff(p1_move_concrete, p2_move_concrete)
        
        # Update history
        history["moves"].append((p1_move_concrete, p2_move_concrete))
        history["scores"][0] += payoff[0]
        history["scores"][1] += payoff[1]
        history["score_history"].append(tuple(history["scores"]))
        history["round"] += 1
        
        # Update abstract histories for AI strategies (needed for next turn)
        if mode == 1:
            # P1 (human) played p1_move_concrete. AI (P2) needs to see this.
            # So append to p1_opp_history_abstract (which is what P2 sees? No, check play_game logic)
            # In play_game:
            # abstract_p2 = strat2.decide(p1_opp_history_abstract)
            # p1_opp_history_abstract.append(self._concrete_to_abstract(game, p1_move))
            # So yes, p1_opp_history_abstract stores P1's moves (abstract) for P2 to see.
            history["p1_opp_history_abstract"].append(self._concrete_to_abstract(game, p1_move_concrete))
            
            # P2 (AI) played p2_move_concrete. P1 (if it were AI) would see this.
            # We track it for consistency.
            history["p2_opp_history_abstract"].append(self._concrete_to_abstract(game, p2_move_concrete))

        return {
            "round_result": {
                "round": history["round"],
                "p1_move": p1_move_concrete,
                "p2_move": p2_move_concrete,
                "payoff": payoff,
                "scores": history["scores"]
            },
            "history": history
        }

    def run_from_config_dict(self, spec: Dict[str, Any]) -> Any:
        """
        Run simulation from a config dict (e.g. uploaded JSON).
        Same logic as run_from_config but takes dict instead of file path.
        """
        # Required fields validation similar to load_batch_config
        if "game" not in spec or "sim_type" not in spec:
            raise ValueError("Missing 'game' or 'sim_type' in config")

        # Normalize game abbrev
        game_raw = str(spec["game"])
        norm = game_raw.lower().replace(" ", "").replace("-", "").replace("_", "").replace("'", "")
        if norm in GAME_ABBREV_MAP:
            spec["game"] = GAME_ABBREV_MAP[norm]
        if spec["game"] not in self.games:
            raise ValueError(f"Invalid game '{spec['game']}'. Available: {list(self.games.keys())}")

        game = spec["game"]
        sim_type = spec.get("sim_type", 0)
        
        # Defaults
        spec.setdefault("rounds", self.default_rounds)
        spec.setdefault("noise", 0.0)
        spec.setdefault("plot", True)

        if sim_type == 0:
            mode = spec.get("mode", 0)
            strat1 = spec.get("strat1")
            strat2 = spec.get("strat2")
            rounds = spec.get("rounds")
            return self.play_game(game, mode, strat1, strat2, rounds)
        elif sim_type == 1:
            return self.repeated_match(
                game,
                spec.get("strat1", "TitForTat"),
                spec.get("strat2", "AlwaysDefect"),
                spec.get("rounds", 100),
                spec.get("noise", 0.0),
            )
        elif sim_type == 2:
            return self.round_robin_tournament(
                game,
                spec.get("rounds_per_match", 100),
                spec.get("repeats", 1),
                spec.get("noise", 0.0),
            )
        elif sim_type == 3:
            return self.evolutionary_simulation(
                game,
                spec.get("pop_size", 100),
                spec.get("generations", 30),
                spec.get("rounds_per_match", 50),
                spec.get("noise", 0.0),
                spec.get("plot", True),
            )
        else:
            raise ValueError(f"Invalid sim_type {sim_type} (0-3 expected)")

    def repeated_match(
        self,
        game_name: str = "PD",
        strat1_name: str = "TitForTat",
        strat2_name: str = "AlwaysDefect",
        rounds: int = 100,
        noise: float = 0.0
    ) -> Dict[str, Any]:
        """
        Feature 1: Single repeated match between two strategies.
        - Default 100 rounds, optional noise (0-0.2) for move flips.
        - Full console output per round + summary.
        """
        print(f"\n--- Single Repeated Match: {strat1_name} vs {strat2_name} (rounds={rounds}, noise={noise}) ---")
        rounds = rounds or 100
        noise = max(0.0, min(0.2, noise or 0.0))
        result = self._play_match(strat1_name, strat2_name, game_name, rounds, noise, verbose=True)
        p1_s, p2_s = result["scores"]
        print(f"Summary: {strat1_name}={p1_s}, {strat2_name}={p2_s} (over {rounds} rounds)")
        return result

    def round_robin_tournament(
        self,
        game_name: str = "PD",
        rounds_per_match: int = 100,
        repeats: int = 1,
        noise: float = 0.0
    ) -> Dict[str, Any]:
        """
        Feature 2: Round-robin tournament (every strat vs every other, incl. self-matches).
        - Uses _play_match (suppressed output) for speed.
        - Averages over repeats, shows ranked leaderboard by total points.
        """
        print(f"\n--- Round-Robin Tournament | Rounds/match={rounds_per_match}, Repeats={repeats}, Noise={noise} ---")
        strats = [s for s in self.strategy_names if s != "StaticSequence"]
        total_scores: Dict[str, float] = {s: 0.0 for s in strats}
        # Full round-robin: every vs every (incl. self-matches, reverse for symmetry)
        for rep in range(repeats):
            for s1 in strats:
                for s2 in strats:
                    res = self._play_match(s1, s2, game_name, rounds_per_match, noise, verbose=False)
                    total_scores[s1] += res["scores"][0]  # accumulate P1 score when s1 plays

        # If repeats >1, totals already summed
        # Rank
        ranked = sorted(total_scores.items(), key=lambda x: x[1], reverse=True)
        print("\nLeaderboard (total points):")
        for rank, (strat, score) in enumerate(ranked, 1):
            print(f"  {rank}. {strat}: {score:.1f} points")
        return {"total_scores": total_scores, "ranking": ranked}

    def evolutionary_simulation(
        self,
        game_name: str = "PD",
        pop_size: int = 100,
        generations: int = 30,
        rounds_per_match: int = 50,
        noise: float = 0.0,
        plot: bool = True
    ) -> Dict[str, Any]:
        """
        Feature 3: Basic evolutionary sim using DEAP GA.
        - Pop of strategy types, fitness via mini-tournaments.
        - Std ops; per-gen stats/freqs; final rank + optional plot.
        - Tuned small for speed (short matches, sampled fitness).
        - Requires: deap, numpy, matplotlib (pip install -r requirements.txt; use venv).
        """
        print(f"\n--- Evolutionary Simulation | Pop={pop_size}, Gens={generations}, Noise={noise} ---")

        # Lazy import for DEAP/numpy/matplotlib (avoids ModuleNotFound on base Python envs;
        # only needed for this feature. See README/requirements.txt + venv setup.)
        try:
            from deap import base, creator, tools
            import numpy as np
            import matplotlib.pyplot as plt
        except ImportError as e:
            raise ImportError(
                "DEAP, numpy, and matplotlib are required for evolutionary simulations. "
                "Install with: source venv/bin/activate && pip install -r requirements.txt"
            ) from e

        # DEAP setup (handle re-runs in same process)
        try:
            creator.create("FitnessMax", base.Fitness, weights=(1.0,))
            creator.create("Individual", list, fitness=creator.FitnessMax)
        except RuntimeError:
            pass  # types already exist

        strat_list = [s for s in self.strategy_names if s != "StaticSequence"]
        n_strats = len(strat_list)

        toolbox = base.Toolbox()
        toolbox.register("attr_idx", random.randint, 0, n_strats - 1)
        # Individual = [strat_idx] for categorical evolution
        toolbox.register("individual", tools.initRepeat, creator.Individual, toolbox.attr_idx, n=1)
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)

        def eval_fitness(individual):
            """Fitness: avg score from quick matches vs sampled opponents (for speed)."""
            strat_name = strat_list[individual[0]]
            score = 0.0
            n_opp = 5  # sample for perf
            short_rounds = max(5, rounds_per_match // 10)
            for _ in range(n_opp):
                opp_name = random.choice(strat_list)
                res = self._play_match(strat_name, opp_name, game_name, short_rounds, noise, verbose=False)
                score += res["scores"][0]
            return (score / n_opp,)

        toolbox.register("evaluate", eval_fitness)
        # GA ops (simple for idx lists; cxUniform safe for len=1 individuals)
        toolbox.register("mate", tools.cxUniform, indpb=0.5)  # uniform swap prob, avoids range err on small chromo
        toolbox.register("mutate", tools.mutUniformInt, low=0, up=n_strats - 1, indpb=0.2)
        toolbox.register("select", tools.selTournament, tournsize=3)

        # Init pop
        pop = toolbox.population(n=pop_size)

        # Stats + freq track
        stats = tools.Statistics(lambda ind: ind.fitness.values[0])
        stats.register("avg", np.mean)
        stats.register("max", np.max)
        freq_history: List[Dict[str, float]] = []

        for gen in range(generations):
            # Evaluate
            fitnesses = list(map(toolbox.evaluate, pop))
            for ind, fit in zip(pop, fitnesses):
                ind.fitness.values = fit
            # Record
            record = stats.compile(pop)
            # Freqs
            idx_counts = [ind[0] for ind in pop]
            freq = {strat_list[i]: idx_counts.count(i) / pop_size for i in range(n_strats)}
            freq_history.append(freq)
            print(f"Gen {gen}: Max={record['max']:.1f}, Avg={record['avg']:.1f}, "
                  f"Freqs={{ {', '.join(f'{k}:{v:.2f}' for k,v in freq.items())} }}")

            # Evolve
            offspring = toolbox.select(pop, len(pop))
            offspring = list(map(toolbox.clone, offspring))
            # Crossover
            for child1, child2 in zip(offspring[::2], offspring[1::2]):
                if random.random() < 0.5:
                    toolbox.mate(child1, child2)
                    del child1.fitness.values
                    del child2.fitness.values
            # Mutation low rate
            for mutant in offspring:
                if random.random() < 0.1:  # low
                    toolbox.mutate(mutant)
                    del mutant.fitness.values
            pop[:] = offspring

        # Re-evaluate any invalid fitness (post last crossover/mutation)
        # Ensures all ind have .fitness.values for final ranking
        invalid_ind = [ind for ind in pop if not ind.fitness.valid]
        if invalid_ind:
            fitnesses = list(map(toolbox.evaluate, invalid_ind))
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit

        # Final ranking
        ranked_final = sorted(
            [(strat_list[ind[0]], ind.fitness.values[0]) for ind in pop],
            key=lambda x: x[1], reverse=True
        )
        print("\nFinal Population Ranking (top):")
        for strat, fit in ranked_final[:5]:
            print(f"  - {strat}: {fit:.1f}")
        winner = ranked_final[0][0]
        print(f"Winner: {winner}")

        # Optional plot freqs
        if plot:
            try:
                # Use TkAgg backend if available to avoid non-interactive warning
                try:
                    import matplotlib
                    matplotlib.use("TkAgg", force=True)
                except Exception:
                    pass
                
                gens = range(generations)
                for s in strat_list:
                    freqs = [f[s] for f in freq_history]
                    plt.plot(gens, freqs, label=s)
                plt.xlabel("Generation")
                plt.ylabel("Frequency")
                plt.title("Strategy Frequencies Over Evolution")
                plt.legend()
                plt.show()  # displays in console env if supported; else skip
            except Exception as e:
                print(f"Plot skipped (e.g., headless): {e}")
                try:
                    fallback_path = "evolution_plot.png"
                    plt.savefig(fallback_path)
                    print(f"Saved evolution plot to {fallback_path}")
                except Exception as save_error:
                    print(f"Plot save failed: {save_error}")

        return {"final_ranking": ranked_final, "winner": winner, "freq_history": freq_history}

    def load_batch_config(self, file_path: str) -> Dict[str, Any]:
        """
        Parse batch run spec from .json or .yaml file.
        - Supports abbrev game (pd/hd/sh), defaults, validation.
        - Safe errors for missing/invalid files/fields.
        - Used by run_from_config for non-interactive CLI.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Batch config file not found: {file_path}")
        path = Path(file_path)
        ext = path.suffix.lower()
        try:
            with open(file_path, "r") as f:
                if ext == ".json":
                    spec = json.load(f)
                elif ext in (".yaml", ".yml"):
                    spec = yaml.safe_load(f)
                else:
                    raise ValueError(f"Unsupported format: {ext} (use .json/.yaml)")
        except Exception as e:
            raise ValueError(f"Parse error in {file_path}: {e}") from e

        # Required fields
        if "game" not in spec or "sim_type" not in spec:
            raise ValueError(f"Missing 'game' or 'sim_type' in {file_path}")

        # Normalize game abbrev (reuse map)
        game = str(spec["game"])
        norm = game.lower().replace(" ", "").replace("-", "").replace("_", "").replace("'", "")
        if norm in GAME_ABBREV_MAP:
            spec["game"] = GAME_ABBREV_MAP[norm]
        if spec["game"] not in self.games:
            raise ValueError(f"Invalid game '{spec['game']}' in {file_path}. Available: {list(self.games.keys())}")

        # Defaults + basic validate
        spec.setdefault("rounds", self.default_rounds)
        spec.setdefault("noise", 0.0)
        spec.setdefault("plot", True)
        if not 0 <= spec.get("noise", 0) <= 0.2:
            raise ValueError(f"Noise must be 0-0.2 in {file_path}")
        # sim_type 0-3 , strats exist etc. (lazy in dispatch)

        print(f"Loaded batch config: {spec.get('description', file_path)}")
        return spec

    def run_from_config(self, file_path: str) -> Any:
        """
        Run simulation from batch config file (non-interactive).
        Dispatches to appropriate sim method based on spec['sim_type'].
        Bypasses menu for automation/CI.
        """
        spec = self.load_batch_config(file_path)
        game = spec["game"]
        sim_type = spec.get("sim_type", 0)
        print(f"\n=== Batch Run from {file_path} (sim_type={sim_type}, game={game}) ===")

        if sim_type == 0:
            # Basic (e.g., auto AI)
            mode = spec.get("mode", 0)
            strat1 = spec.get("strat1")
            strat2 = spec.get("strat2")
            rounds = spec.get("rounds")
            return self.play_game(game, mode, strat1, strat2, rounds)
        elif sim_type == 1:
            # Repeated match
            return self.repeated_match(
                game,
                spec.get("strat1", "TitForTat"),
                spec.get("strat2", "AlwaysDefect"),
                spec.get("rounds", 100),
                spec.get("noise", 0.0),
            )
        elif sim_type == 2:
            # Tournament
            return self.round_robin_tournament(
                game,
                spec.get("rounds_per_match", 100),
                spec.get("repeats", 1),
                spec.get("noise", 0.0),
            )
        elif sim_type == 3:
            # Evo
            return self.evolutionary_simulation(
                game,
                spec.get("pop_size", 100),
                spec.get("generations", 30),
                spec.get("rounds_per_match", 50),
                spec.get("noise", 0.0),
                spec.get("plot", True),
            )
        else:
            raise ValueError(f"Invalid sim_type {sim_type} in {file_path} (0-3 expected)")

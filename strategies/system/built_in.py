from abc import ABC, abstractmethod
from typing import List, Dict, Type
import random

class Strategy(ABC):
    """
    Base abstract class for game strategies.
    Subclasses implement decide() based on opponent's history.
    All strategies loaded dynamically from system/ and custom/.
    """
    @abstractmethod
    def decide(self, opponent_history: List[str]) -> str:
        """
        Decide next move based on opponent's move history (abstract 'C'/'D').
        Returns: 'C' (coop-like) or 'D' (defect-like) for semantic compatibility.
        """
        pass

class AlwaysCooperate(Strategy):
    """Always cooperates, regardless of history. [system]"""
    def decide(self, opponent_history: List[str]) -> str:
        return 'C'

class AlwaysDefect(Strategy):
    """Always defects, regardless of history. [system]"""
    def decide(self, opponent_history: List[str]) -> str:
        return 'D'

class TitForTat(Strategy):
    """
    Cooperates first, then copies opponent's last move.
    Classic forgiving strategy. [system]
    """
    def decide(self, opponent_history: List[str]) -> str:
        if not opponent_history:
            return 'C'  # Start with cooperate
        return opponent_history[-1]  # Mirror last move

class GrimTrigger(Strategy):
    """
    Cooperates until opponent defects once, then always defects.
    Punitive strategy. [system]
    """
    def decide(self, opponent_history: List[str]) -> str:
        if 'D' in opponent_history:
            return 'D'  # Permanent punishment
        return 'C'

class StaticSequence(Strategy):
    """
    Plays a fixed sequence of moves provided at initialization.
    If rounds exceed sequence length, it cycles or errors (here errors for simplicity as per requirement).
    """
    def __init__(self, sequence: List[str]):
        self.sequence = sequence
        self.current_round = 0

    def decide(self, opponent_history: List[str]) -> str:
        if self.current_round >= len(self.sequence):
            raise ValueError("Static sequence exhausted (rounds > sequence length)")
        move = self.sequence[self.current_round]
        self.current_round += 1
        return move

class RandomMove(Strategy):
    """Chooses randomly between 'C' and 'D' every move. [system]"""
    def decide(self, opponent_history: List[str]) -> str:
        return random.choice(['C', 'D'])

# Note: registry built dynamically by discovery; no static dict here
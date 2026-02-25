import unittest
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import from strategies package (auto-discovery from system/ + custom/)
# Use registry for dynamic classes (Always... + ForgivingTitForTat); avoids hardcoding
from strategies import STRATEGY_REGISTRY, Strategy

class TestStrategies(unittest.TestCase):
    """Tests for strategies.py: each strategy behavior with various histories."""

    def setUp(self):
        """Instantiate strategy classes from registry for testing (dynamic system/ + custom/)."""
        # Use registry to support dynamic loading/ForgivingTitForTat
        self.always_coop = STRATEGY_REGISTRY["AlwaysCooperate"]()
        self.always_defect = STRATEGY_REGISTRY["AlwaysDefect"]()
        self.tit_for_tat = STRATEGY_REGISTRY["TitForTat"]()
        self.grim_trigger = STRATEGY_REGISTRY["GrimTrigger"]()
        self.forgiver = STRATEGY_REGISTRY["ForgivingTitForTat"]()
        self.random_move = STRATEGY_REGISTRY["RandomMove"]()

    def test_strategy_registry(self):
        """Test registry contains all strategies and maps to classes.
        Now dynamic from system/ + custom/ folders (7 total incl. ForgivingTitForTat, StaticSequence, RandomMove).
        """
        # Expect built-in (6) + custom Forgiving
        expected = [
            "AlwaysCooperate",
            "AlwaysDefect",
            "TitForTat",
            "GrimTrigger",
            "ForgivingTitForTat",
            "StaticSequence",
            "RandomMove"
        ]
        self.assertEqual(sorted(STRATEGY_REGISTRY.keys()), sorted(expected))
        # Verify instantiable + source comment in doc
        for name, cls in STRATEGY_REGISTRY.items():
            self.assertTrue(issubclass(cls, Strategy))
            if name == "StaticSequence":
                instance = cls(["C"])
            else:
                instance = cls()
            self.assertIsInstance(instance, Strategy)

    def test_custom_strategy_forgiving_tit_for_tat(self):
        """Test custom strat from custom/ folder (ForgivingTitForTat)."""
        # Start C
        self.assertEqual(self.forgiver.decide([]), "C")
        # Mirror
        self.assertEqual(self.forgiver.decide(["D"]), "D")
        # Forgive after two D's
        self.assertEqual(self.forgiver.decide(["D", "D"]), "C")
        self.assertEqual(self.forgiver.decide(["C", "D", "D"]), "C")

    def test_always_cooperate(self):
        """AlwaysCooperate: always returns 'C' regardless of history."""
        self.assertEqual(self.always_coop.decide([]), "C")
        self.assertEqual(self.always_coop.decide(["D", "C", "D"]), "C")
        self.assertEqual(self.always_coop.decide(["C"] * 10), "C")

    def test_always_defect(self):
        """AlwaysDefect: always returns 'D' regardless of history."""
        self.assertEqual(self.always_defect.decide([]), "D")
        self.assertEqual(self.always_defect.decide(["C", "D"]), "D")
        self.assertEqual(self.always_defect.decide(["D"] * 5), "D")

    def test_tit_for_tat(self):
        """TitForTat: starts with C, then mirrors opponent's last move."""
        # Empty history: cooperate first
        self.assertEqual(self.tit_for_tat.decide([]), "C")
        # Mirror last
        self.assertEqual(self.tit_for_tat.decide(["C"]), "C")
        self.assertEqual(self.tit_for_tat.decide(["D"]), "D")
        self.assertEqual(self.tit_for_tat.decide(["C", "D", "C"]), "C")  # last='C'

    def test_grim_trigger(self):
        """GrimTrigger: C until any D seen, then permanent D."""
        # Initial: C
        self.assertEqual(self.grim_trigger.decide([]), "C")
        self.assertEqual(self.grim_trigger.decide(["C", "C"]), "C")
        # Once D seen: forever D
        self.assertEqual(self.grim_trigger.decide(["C", "D"]), "D")
        self.assertEqual(self.grim_trigger.decide(["D"]), "D")
        # Stays D even after
        self.assertEqual(self.grim_trigger.decide(["C", "D", "C", "C"]), "D")

    def test_random_move(self):
        """RandomMove: returns 'C' or 'D'."""
        for _ in range(10):
            self.assertIn(self.random_move.decide([]), ["C", "D"])

    def test_abstract_base(self):
        """Strategy ABC: cannot instantiate directly (abstract)."""
        with self.assertRaises(TypeError):
            Strategy()  # abstractmethod

if __name__ == '__main__':
    unittest.main()

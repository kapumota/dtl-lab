import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "compensation", Path(__file__).resolve().parents[1] / "compensation.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ClassificationTests(unittest.TestCase):
    def test_wrong_action_is_error(self):
        self.assertEqual(module.classify(13, "Action property Other is violated.", "TerminalStable", True), "ERROR")

    def test_named_action_is_violation(self):
        self.assertEqual(module.classify(13, "Action property TerminalStable is violated.", "TerminalStable", True), "VIOLATED")

    def test_infrastructure_failure_is_error(self):
        self.assertEqual(module.classify(1, "Action property TerminalStable is violated.", "TerminalStable", True), "ERROR")

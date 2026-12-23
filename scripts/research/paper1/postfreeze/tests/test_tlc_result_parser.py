"""El parser de TLC no debe contar un fallo de la herramienta como mutante detectado."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
PARSER = ROOT / "scripts/formal/parse_tlc_results.py"
HEADER = "TLC2 Version 2.19 of 08 August 2024\n"
STATES = "16 states generated, 10 distinct states found, 0 states left on queue.\n"


class TlcResultParserTests(unittest.TestCase):
    def outcome(self, stdout, rc, expected=""):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "m.cfg").write_text("SPECIFICATION Spec\nINVARIANT TerminalStateIrreversibility\n")
            (work / "m.tla").write_text("")
            (work / "out").write_text(HEADER + stdout)
            (work / "err").write_text("")
            (work / "time").write_text("Elapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\nMaximum resident set size (kbytes): 1000\n")
            return subprocess.run(
                [sys.executable, str(PARSER), "--run-id", "r", "--kind", "mutant", "--spec", str(work / "m.tla"),
                 "--config", str(work / "m.cfg"), "--stdout", str(work / "out"), "--stderr", str(work / "err"),
                 "--time-log", str(work / "time"), "--exit-code", str(rc), "--expect", "failure",
                 "--expected-property", expected, "--rows", str(work / "rows.csv"), "--summary", str(work / "s.json")],
                capture_output=True, text=True).returncode

    def test_named_counterexample_is_detection(self):
        text = "Error: Invariant TerminalStateIrreversibility is violated.\n" + STATES
        self.assertEqual(0, self.outcome(text, 12, "TerminalStateIrreversibility"))

    def test_tool_failure_is_not_detection(self):
        self.assertEqual(1, self.outcome("Error: java.lang.OutOfMemoryError\n" + STATES, 1))

    def test_other_property_is_not_detection(self):
        text = "Error: Invariant TerminalStateIrreversibility is violated.\n" + STATES
        self.assertEqual(1, self.outcome(text, 12, "DecisionConsistency"))


if __name__ == "__main__":
    unittest.main()

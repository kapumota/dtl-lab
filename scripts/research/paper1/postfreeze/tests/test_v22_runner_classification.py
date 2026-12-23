import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("run_v22_reconstruction", ROOT/"witnesses"/"run_v22_reconstruction.py")
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class V22OutputTests(unittest.TestCase):
    def test_expected_state_invariant(self):
        self.assertEqual(mod.classify("Error: Invariant Atomicity is violated.","Atomicity",1),"K")
    def test_wrong_state_invariant(self):
        self.assertEqual(mod.classify("Error: Invariant QuorumRequired is violated.","Atomicity",1),"OTRO:QuorumRequired")
    def test_action_property(self):
        self.assertEqual(mod.classify("Error: Action property DecisionStable is violated.","DecisionStable",1),"K")
    def test_wrong_action_property(self):
        self.assertEqual(mod.classify("Error: Action property TerminalStable is violated.","DecisionStable",1),"OTRO:TerminalStable")
    def test_success(self):
        self.assertEqual(mod.classify("Model checking completed. No error has been found.",None,0),"S")
    def test_error_cannot_be_a_success(self):
        self.assertEqual(mod.classify("Model checking completed. No error has been found.\nFatal JVM crash",None,2),"ERROR")
    def test_other_error(self):
        self.assertEqual(mod.classify("Could not find module CrossShardCommitV2",None,1),"ERROR")

if __name__=="__main__": unittest.main()

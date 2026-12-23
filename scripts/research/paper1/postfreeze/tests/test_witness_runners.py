"""Unit regressions for log classification; no formal tool is required."""
import importlib.util
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'witnesses' / filename)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

class WitnessRunnerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tlc = module('tlc_witness', 'run_witnesses.py')
        cls.alloy = module('alloy_witness', 'run_alloy_witnesses.py')

    def test_all_witnesses_have_expected_labels(self):
        self.assertEqual(len(self.tlc.PLAN), 52)
        self.assertEqual(len(self.alloy.W), 13)
        self.assertIn('UNREACHABLE', {x[3] for x in self.tlc.PLAN})

    def test_tlc_bad_process_is_not_unreachable(self):
        p = SimpleNamespace(returncode=1, stdout='No error has been found\n', stderr='FATAL')
        with tempfile.TemporaryDirectory() as td, patch.object(self.tlc.subprocess, 'run', return_value=p):
            status, states, _ = self.tlc.run(Path('/tmp/no-jar.jar'), Path(td), 'W01', 'V1_SMALL', 2)
        self.assertEqual(status, 'ERROR')

    def test_tlc_true_unreachable_requires_zero_exit(self):
        p = SimpleNamespace(returncode=0, stdout='No error has been found\n', stderr='')
        with tempfile.TemporaryDirectory() as td, patch.object(self.tlc.subprocess, 'run', return_value=p):
            status, states, _ = self.tlc.run(Path('/tmp/no-jar.jar'), Path(td), 'W05', 'V1_SMALL', 2)
        self.assertEqual(status, 'UNREACHABLE')

    def test_tlc_violation_is_reachability_witness(self):
        p = SimpleNamespace(returncode=12, stdout='Invariant NotReach_W01 is violated.\nState 1: x\nState 2: y\n', stderr='')
        with tempfile.TemporaryDirectory() as td, patch.object(self.tlc.subprocess, 'run', return_value=p):
            status, states, log = self.tlc.run(Path('/tmp/no-jar.jar'), Path(td), 'W01', 'V1_SMALL', 2)
        self.assertEqual((status, states), ('REACHED', 2))

    def test_tlc_timeout_is_distinct(self):
        from subprocess import TimeoutExpired
        with tempfile.TemporaryDirectory() as td, patch.object(self.tlc.subprocess, 'run', side_effect=TimeoutExpired('tlc', 1800)):
            status, _, _ = self.tlc.run(Path('/tmp/no-jar.jar'), Path(td), 'W01', 'V1_SMALL', 2)
        self.assertEqual(status, 'TIMEOUT')

    def test_alloy_generated_model_contains_one_run_per_witness(self):
        text = self.alloy.build('module CrossShardCommit\ncheck Invalid for 3\n')
        self.assertNotIn('check Invalid', text)
        self.assertEqual(text.count('\nrun WA'), 13)

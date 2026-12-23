import importlib.util
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(filename):
    spec=importlib.util.spec_from_file_location(filename,ROOT/'witnesses'/filename)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
class PostfreezeTests(unittest.TestCase):
    def test_extraction_accepts_all_four_original_implications(self):
        m=load('generate_antecedent_witnesses.py')
        path=ROOT.parents[3]/'specs/tla/CrossShardCommit.tla'
        self.assertTrue(path.exists())
        raw=path.read_text(); module,rows=m.render(raw)
        self.assertEqual(len(rows),4)
        self.assertIn('NotReach_EventuallyReleasedAfterTimeout',module)
    def test_unexpected_antecedent_fails_closed(self):
        m=load('generate_antecedent_witnesses.py')
        a='P ==\n  \\A t \\in Transfers : another[t] => TRUE\n'
        with self.assertRaises(ValueError):m.extract(a,'P')

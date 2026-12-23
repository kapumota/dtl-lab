"""Optional live TLC test: executes only when TLC_JAR points to the pinned tool."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

class TLCModelSanityTest(unittest.TestCase):
    def test_unreachable_is_distinct_from_counterexample(self):
        jar = Path(os.environ.get('TLC_JAR', '/no-such-tlc-jar'))
        if not jar.is_file():
            self.skipTest('requires TLC_JAR pointing to pinned TLC artifact')
        module = r'''---- MODULE MiniReach ----
EXTENDS Naturals
VARIABLE x
Init == x = 0
Next == x = 0 /\ x' = 1
Spec == Init /\ [][Next]_x
TypeOK == x \in {0, 1}
NotReach1 == x # 1
NotReach2 == x # 2
====
'''
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            (work/'MiniReach.tla').write_text(module)
            for inv, should_reach in [('NotReach1', True), ('NotReach2', False)]:
                (work/'MiniReach.cfg').write_text('SPECIFICATION Spec\nINVARIANT TypeOK\nINVARIANT ' + inv + '\n')
                p = subprocess.run(['java','-cp',str(jar),'tlc2.TLC','-deadlock','-workers','1',
                                     '-config','MiniReach.cfg','MiniReach.tla'],
                                   cwd=work, capture_output=True, text=True, timeout=60)
                out = p.stdout + p.stderr
                if should_reach:
                    self.assertIn('Invariant ' + inv + ' is violated', out)
                else:
                    self.assertEqual(p.returncode,0,out[-2000:])
                    self.assertIn('No error has been found',out)

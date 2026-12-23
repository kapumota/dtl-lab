import csv
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from pilots import checkpoints,generate,ROOT
from witnesses import generate_antecedent_witnesses as gen
from witnesses import run_alloy_witnesses as alloy
from witnesses import run_witnesses as tlc

class CandidateTests(unittest.TestCase):
    def test_unsupported_grammar(self):
        for body in ['(status[t] = "Aborted" /\\ locked[t]) => TRUE',
                     'destinationCredit[t] => TRUE => FALSE',
                     'destinationCredit[t] =>', 'destinationCredit[t] => TRUE \\/ FALSE',
                     '\\E i \\in Transfers : TRUE => FALSE']:
            with self.subTest(body=body),self.assertRaises(ValueError):
                gen.extract('P == \\A t \\in Transfers : '+body,'P')

    def test_alloy_scope(self):
        src=(ROOT/'specs/alloy/CrossShardCommit.als').read_text()
        candidate=alloy.quorum_model(src)
        self.assertEqual(candidate.replace('#s.votes[t] >= 3','#s.votes[t] >= 2'),src)
        self.assertEqual(candidate.count('#s.votes[t] >= 3'),2)

    def test_abort_constants(self):
        with tempfile.TemporaryDirectory() as t:
            tasks=generate("v11",Path(t))
            prefixes={next(work.glob("*.cfg")).read_text().split("SPECIFICATION")[0] for work,*_ in tasks}
            self.assertEqual(len(prefixes),1)
            cfg=prefixes.pop()
            self.assertIn("EnableTimeout = TRUE",cfg)
            self.assertIn("DelayedCopies = {1}",cfg)
            self.assertEqual([(p,e) for _,_,p,e in tasks][-1],("NotReach_W05","REACHED"))

    def test_credit_before_rollback_preserved(self):
        f=next((ROOT/'docs/research/paper1').rglob('G2P3_TESTIGOS_JAVA.tsv'))
        rows=list(csv.DictReader(f.read_text().splitlines(),delimiter='\t'))
        r=rows[-1]
        self.assertEqual(checkpoints(r),[(False,False),(True,False),(True,True),(False,False)])
        with self.assertRaises(ValueError):
            checkpoints(dict(r,stages=r['stages'].replace('DESTINATION_CREDITED,','')))

    def test_no_spurious_deadlock(self):
        with tempfile.TemporaryDirectory() as t, patch.object(tlc.subprocess,'run') as runner:
            runner.return_value=tlc.subprocess.CompletedProcess([],0,"No error has been found","")
            self.assertEqual(tlc.run(Path("unused"),Path(t),"W05","V1_SMALL",1)[0],"UNREACHABLE")
            self.assertIn("-deadlock",runner.call_args.args[0])
            runner.return_value=tlc.subprocess.CompletedProcess([],11,"Error: Deadlock reached.","")
            self.assertEqual(tlc.run(Path("unused"),Path(t),"W05","V1_SMALL",1)[0],"ERROR")

    def test_alloy_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'receipt.json'
            path.write_text(json.dumps({'commands':{'A':{'name':'A','type':'run','solution':[{}]},'B':{'name':'B','type':'run'}}}))
            self.assertEqual(alloy.read_receipt(path, ['A','B','C']),{'A':'SAT','B':'UNSAT'})

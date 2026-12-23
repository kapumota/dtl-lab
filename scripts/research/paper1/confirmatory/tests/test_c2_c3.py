"""Regresiones del instrumento, no observaciones del corpus confirmatorio."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import undo
import analizar

class C2Tests(unittest.TestCase):
    def test_profiles(self):
        cases = {
            'Live': ('V', 'si'), 'MixEL': ('M', 'si'), 'MixTL': ('M', 'no'),
            'MixET': ('M', 'no'), 'Nested': ('V', 'no'), 'Alias': ('M', 'no'),
            'Ref': ('R', 'no'), 'State': ('E', 'no'), 'Missing': ('O', 'desconocido'),
        }
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'P.tla').write_text(r'''---- MODULE P ----
VARIABLE x
Live == <>(x = 1)
State == [](x = 0)
Action == [][x' = x]_x
MixEL == State /\ Live
MixTL == Action /\ Live
MixET == State /\ Action
Nested == <>(x = 1) \/ [][x' = x]_x
Alias == MixTL
Ref == x = 0 /\ [][x' = x]_x
====
''')
            for prop, expected in cases.items():
                with self.subTest(prop=prop):
                    profile = undo.property_profile(d, 'P', prop)
                    self.assertEqual((profile['label'], undo.c2_eligibility([profile])), expected)
            self.assertEqual(undo.c2_eligibility([undo.property_profile(d, 'P', p) for p in ['Live','Action']]), 'no')
            self.assertEqual(undo.c2_eligibility([undo.property_profile(d, 'P', p) for p in ['Live','Missing']]), 'desconocido')

    def test_legacy_and_filter(self):
        with self.assertRaises(ValueError): analizar.c2_rows([{'classes':'M'}])
        rows = [{'c2_eligible': v} for v in ('si','no','desconocido')]
        self.assertEqual(analizar.c2_rows(rows), rows[:1])

class C3Tests(unittest.TestCase):
    def row(self, values=None, complete=True):
        return dict(project='p', spec='s', c3_inventory='completo' if complete else '', c3_details=json.dumps([dict(id=k,status=v) for k,v in (values or {}).items()]))

    def state(self, *rows): return analizar.c3_states(rows)['p','s']

    def test_same_antecedent(self):
        self.assertEqual(self.state(self.row({'a':'no_alcanzado','b':'alcanzado'}), self.row({'a':'no_alcanzado','b':'alcanzado'})), ('si',True))

    def test_different_antecedents(self):
        self.assertEqual(self.state(self.row({'a':'no_alcanzado','b':'alcanzado'}), self.row({'a':'alcanzado','b':'no_alcanzado'})), ('no',True))

    def test_unknown_and_missing(self):
        for other in [self.row({'a':'desconocido'}),self.row(),self.row(complete=False),self.row({'b':'no_alcanzado'})]:
            with self.subTest(other=other):
                self.assertEqual(self.state(self.row({'a':'no_alcanzado'}),other), ('desconocido',True))
        self.assertEqual(self.state(self.row(complete=False)), ('sin_inventario',False))
        self.assertEqual(self.state(self.row()), ('sin_antecedentes',False))

    def test_known_witness_with_other_unknown(self):
        self.assertEqual(self.state(self.row({'a':'no_alcanzado','b':'desconocido'}),self.row({'a':'no_alcanzado','b':'desconocido'})), ('si',True))

    def test_identity_and_nested_context(self):
        d = ROOT / 'known_answer'
        a = undo.antecedent_inventory(d,'T13_anidada',['Anid','Equi'])
        b = undo.antecedent_inventory(d,'T13_anidada',['Equi','Anid'])
        self.assertEqual(len(a),3)
        self.assertEqual({x['id'] for x in a},{x['id'] for x in b})
        self.assertEqual(len({x['id'] for x in a}),3)
        self.assertTrue(all(x['path'][0][0]=='q' for x in a))

    def test_tlc_verdict(self):
        self.assertEqual(undo.antecedent_verdict(12,'Error: Invariant UWit is violated.'),'alcanzado')
        self.assertEqual(undo.antecedent_verdict(0,'Model checking completed.'),'no_alcanzado')
        self.assertEqual(undo.antecedent_verdict(151,'Error: The invariant of UWit is equal to FALSE'),'alcanzado')
        for code, log in [(-1,'LIMITE AGOTADO'),(12,'Invariant Other is violated'),(13,'Error'),(11,'Deadlock')]:
            self.assertEqual(undo.antecedent_verdict(code,log),'desconocido')

    def test_no_legacy_fallback(self):
        with self.assertRaises(ValueError): analizar.c3_states([{'project':'p','spec':'s','unreached':'1'}])

if __name__ == '__main__': unittest.main()

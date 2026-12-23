#!/usr/bin/env python3
r"""Extrae antecedentes de un subconjunto seguro de invariantes TLA+.

NO es un parser general TLA+ ni sirve para probar un teorema. Falla cerrado
si cambia la estructura de las cuatro implicaciones V1 reconocidas.
Para P1, P6 y P7 se mantienen testigos escritos manualmente: no son
implicaciones de la forma \A t \in Transfers : antecedente => consecuente.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

PROPERTIES = (
    'DestinationCreditRequiresValidReceipt',
    'DecisionConsistency',
    'EventuallyReleasedAfterTimeout',
    'QuorumRequired',
)
# Conservador: solo variables de estado y comparaciones de igualdad simples.
ALLOWED = re.compile(r'(?:destinationCredit\[t\]|status\[t\]\s*=\s*"(?:Committed|Aborted)")\Z')

def extract(text, prop):
    match = re.search(r'(?ms)^'+re.escape(prop)+r'\s*==\s*(.*?)(?=^[A-Za-z][\w]*\s*==|\Z)', text)
    if not match:
        raise ValueError(f'{prop}: no se encontró su definición')
    body = match.group(1).strip()
    quan = re.fullmatch(r'\\A\s+t\s+\\in\s+Transfers\s*:\s*(.*?)\s*=>\s*(.*?)\s*',body,flags=re.S)
    if not quan or body.count("=>") != 1 or not quan.group(2).strip():
        raise ValueError(f'{prop}: no corresponde a implicación universal simple')
    ant = ' '.join(quan.group(1).split())
    right = " ".join(quan.group(2).split())
    allowed_right = {
        r"/\ locked[t] /\ receiptOwner[t] = targetShard[t] /\ receiptUseCount[t] = 1",
        "~fundsReleased[t]", "fundsReleased[t]", "Cardinality(votes[t]) >= Quorum", "TRUE", "FALSE",
    }
    if right not in allowed_right:
        raise ValueError(f"{prop}: consecuente fuera de la gramática admitida")
    if not ALLOWED.fullmatch(ant):
        raise ValueError(f'{prop}: antecedente no permitido: {ant!r}')
    return ant

def render(source):
    sha = hashlib.sha256(source.encode()).hexdigest()
    lines = [f'---- MODULE GeneratedAntecedentWitness ----',
        'EXTENDS CrossShardCommit',
        f'\\* Generado de CrossShardCommit.tla; SHA-256: {sha}',
        '\\* Testigo: TLC halla contraejemplo a NotReach_* si el antecedente es alcanzable.',
        '\\* No inferir no-vacuidad de otros disyuntos; revisar cada obligación por separado.',
        '']
    rows=[]
    for prop in PROPERTIES:
        ant=extract(source,prop)
        lines.extend([f'Antecedent_{prop} == \\E t \\in Transfers : ({ant})',
                      f'NotReach_{prop} == ~Antecedent_{prop}', ''])
        rows.append((prop,ant,sha))
    lines.append('====')
    return '\n'.join(lines)+'\n', rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',required=True,type=Path)
    ap.add_argument('--out',type=Path,default=Path('GeneratedAntecedentWitness.tla'))
    ap.add_argument('--manifest',type=Path,default=Path('generated-antecedents.csv'))
    ap.add_argument('--check',action='store_true',help='comparar bytes de artefactos ya generados')
    a=ap.parse_args()
    source=a.model.read_text(encoding='utf-8')
    module,rows=render(source)
    import io
    buf=io.StringIO(); w=csv.writer(buf); w.writerow(('property','antecedent','source_sha256')); w.writerows(rows)
    if a.check:
        if not a.out.is_file() or a.out.read_text()!=module or not a.manifest.is_file() or a.manifest.read_text()!=buf.getvalue().replace("\r\n", "\n"):
            raise SystemExit('FAIL: los testigos no corresponden a la fuente actual')
        print('PASS: fuente y testigos coinciden');return
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.manifest.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(module,encoding='utf-8')
    a.manifest.write_text(buf.getvalue().replace("\r\n", "\n"),encoding='utf-8')
    print(f'Generadas {len(rows)} implicaciones admitidas; SHA-256 fuente: {rows[0][2]}')
if __name__=='__main__':main()

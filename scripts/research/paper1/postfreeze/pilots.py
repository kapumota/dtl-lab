"""Pilotos independientes. Cada salida contiene configuraciones, comandos y resultados."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(HERE/"witnesses"))
sys.path.insert(0,str(HERE.parent/"g2_p3"))
from run_witnesses import BASE, PROFILES
from generate_antecedent_witnesses import render
from verificar_decision_g2_p3 import check_witnesses, digest, MODEL_SHA256

OBSERVER = r'''---- MODULE Effects ----
EXTENDS MC, Sequences
VARIABLE pos
Trace == __TRACE__
Effects == <<srcState["t1"] = "Debited", credited["t1"] > 0>>
AllVars == <<vars,pos>>
Start == Init /\ pos = 1 /\ Effects = Trace[1]
Step == /\ Next
        /\ \/ /\ Effects' = Effects /\ pos' = pos
           \/ /\ pos < Len(Trace) /\ Effects' = Trace[pos+1] /\ pos' = pos+1
ObsSpec == Start /\ [][Step]_AllVars
NotComplete == pos # Len(Trace)
====
'''

def checkpoints(row):
    stages = [x for x in row["stages"].split(",") if x != "FAILURE_POINT_REACHED"]
    expected = ["BEGIN","PREPARED","RECEIPT_CONSUMED"]
    for flag,stage in [("saw_debit","SOURCE_DEBITED"),("saw_credit","DESTINATION_CREDITED")]:
        if row[flag]=="true": expected.append(stage)
    expected += ["COMMIT_COMPLETED"] if row["scenario"]=="normal" else ["ROLLBACK_STARTED","ROLLBACK_COMPLETED"]
    if expected != stages:
        raise ValueError("Orden o efecto incompatible: "+row["scenario"])
    trace = [(False,False)]
    for stage in stages:
        if stage=="SOURCE_DEBITED": trace.append((True,False))
        if stage=="DESTINATION_CREDITED": trace.append((True,True))
        if stage=="ROLLBACK_COMPLETED" and trace[-1] != (False,False): trace.append((False,False))
    return trace

def generate(kind,out):
    tla = ROOT/"specs/tla"
    tasks=[]
    if kind=="generated":
        original=tla/"CrossShardCommit.tla"
        module,items=render(original.read_text())
        for prop,ant,source_hash in items:
            work=out/prop; work.mkdir()
            shutil.copy(original,work)
            (work/"GeneratedAntecedentWitness.tla").write_text(module)
            inv="NotReach_"+prop
            constants="".join(f"  {k} = {v}\n" for k,v in BASE.items())
            (work/"GeneratedAntecedentWitness.cfg").write_text("CONSTANTS\n"+constants+"SPECIFICATION Spec\nINVARIANT TypeOK\nINVARIANT "+inv+"\n")
            expected="UNREACHABLE" if prop=="EventuallyReleasedAfterTimeout" else "REACHED"
            tasks.append((work,"GeneratedAntecedentWitness",inv,expected))
        return tasks
    if kind=="g2":
        model = tla/"research/paper1_v2_2"
        if digest(model/"CrossShardCommitV2.tla")!=MODEL_SHA256: raise ValueError("SHA V2.2")
        histories = ROOT/"docs/research/paper1/evidencia-gates-2026-11-20/g2_p3/G2P3_TESTIGOS_JAVA.tsv"
        check_witnesses(histories)
        for row in csv.DictReader(histories.read_text().splitlines(),delimiter="\t"):
            work=out/row["scenario"]; work.mkdir()
            trace=checkpoints(row)
            text="<<"+", ".join("<<"+", ".join(str(b).upper() for b in pair)+">>" for pair in trace)+">>"
            for f in ("CrossShardCommitV2.tla","MC.tla"): shutil.copy(model/f,work)
            (work/"Effects.tla").write_text(OBSERVER.replace("__TRACE__",text))
            pre=(model/"correct_shared.cfg").read_text().split("SPECIFICATION")[0]
            (work/"Effects.cfg").write_text(pre+"SPECIFICATION ObsSpec\nINVARIANT TypeOK\nINVARIANT NotComplete\n")
            expect="REACHED" if len(trace)==1 or row["scenario"]=="normal" else "UNREACHABLE"
            tasks.append((work,"Effects","NotComplete",expect))
        return tasks
    c=dict(BASE)
    if kind=="v11": c.update(PROFILES["RQ4_TIMEOUT"])
    if kind=="reduced": c.update(Shards="{s1,s2,s3,s4}",Validators="{v1,v2,v3,v4}",Quorum="3",ReceiptCopies="2")
    if kind=="quorum": c.update(PROFILES["V1_MEDIUM"],Quorum="3")
    checks={"v11":[("NoValueLossAtTermination","PASS"),("TerminalStateIrreversibility","PASS"),("NotReach_W05","REACHED")],
            "reduced":[("NoReceiptReplay","PASS"),("NotReach_W04","REACHED")],
            "quorum":[("QuorumRequired","PASS"),("NotReach_W04","REACHED")]}[kind]
    for prop,expected in checks:
        work=out/prop;work.mkdir()
        shutil.copy(tla/"CrossShardCommit.tla",work)
        shutil.copy(HERE/"witnesses/CrossShardCommitWitness.tla",work)
        (work/"CrossShardCommitWitness.cfg").write_text("CONSTANTS\n"+"".join(f"  {k} = {v}\n" for k,v in c.items())+"SPECIFICATION Spec\nINVARIANT TypeOK\nINVARIANT "+prop+"\n")
        tasks.append((work,"CrossShardCommitWitness",prop,expected))
    return tasks

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind",choices=["g2","v11","reduced","quorum","generated"])
    ap.add_argument("output",type=Path)
    ap.add_argument("--jar",type=Path)
    ap.add_argument("--seconds",type=int,default=120)
    a=ap.parse_args()
    if not 1<=a.seconds<=300: ap.error("límite por caso 1..300 s")
    if a.jar and digest(a.jar)!="936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88": ap.error("JAR incorrecto")
    a.output.mkdir(parents=True,exist_ok=False)
    results=[]
    for work,module,prop,expected in generate(a.kind,a.output):
        cmd=["java","-Xmx1024m","-cp",str(a.jar.resolve()) if a.jar else "TLC_JAR","tlc2.TLC","-deadlock","-workers","1","-config",module+".cfg",module+".tla"]
        start=time.monotonic(); rc=None; status="NOT_RUN"
        if a.jar:
            with (work/"stdout").open("wb") as so,(work/"stderr").open("wb") as se:
                try: rc=subprocess.run(cmd,cwd=work,stdout=so,stderr=se,timeout=a.seconds).returncode
                except subprocess.TimeoutExpired: status="TIMEOUT"
            if rc is not None:
                output=(work/"stdout").read_text()+(work/"stderr").read_text()
                if rc==12 and (f"Invariant {prop} is violated" in output or f"Invariant {prop} is violated by the initial state" in output):
                    status="REACHED" if expected!="PASS" else "FAIL"
                elif rc==0 and "Model checking completed. No error has been found" in output:
                    status="PASS" if expected=="PASS" else "UNREACHABLE"
                else: status="ERROR"
        results.append(dict(case=work.name,expected=expected,observed=status,rc=rc,argv=cmd,seconds=time.monotonic()-start,timeout=a.seconds,hashes={p.name:digest(p) for p in work.iterdir() if p.suffix in (".cfg",".tla")}))
    (a.output/"summary.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps([(r["case"],r["observed"]) for r in results]))
    return int(bool(a.jar) and any(r["expected"]!=r["observed"] for r in results))

if __name__=="__main__": raise SystemExit(main())

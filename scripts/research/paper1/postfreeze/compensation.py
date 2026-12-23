"""Extiende V2.2 con una accion de restauracion y mide que historias Java admite y que propiedades pierde.

El modelo congelado no se modifica. Cada caso se ejecuta sobre una copia con TLC 1.7.4.
Variante retract: la restauracion retira tambien la decision del coordinador.
Variante keep: la decision Commit permanece y solo se deshacen los efectos.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from pilots import OBSERVER, checkpoints, digest  # noqa: E402

MODEL = ROOT / "specs/tla/research/paper1_v2_2"
HISTORIES = ROOT / "docs/research/paper1/evidencia-gates-2026-11-20/g2_p3/G2P3_TESTIGOS_JAVA.tsv"
JAR_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
COMPENSATION = r'''---- MODULE Compensation ----
EXTENDS MC

\* Restaura en un paso los efectos locales de un intento de commit fallido.
Restore(t) ==
    LET u == InputOf[t] IN
    /\ decision[t] = "Commit"
    /\ srcState[t] = "Debited"
    /\ srcState' = [srcState EXCEPT ![t] = "Locked"]
    /\ spent' = [spent EXCEPT ![u] = FALSE]
    /\ lockOwner' = [lockOwner EXCEPT ![u] = t]
    /\ dstState' = [dstState EXCEPT ![t] = "Prepared"]
    /\ credited' = [credited EXCEPT ![t] = 0]
    /\ bal' = [bal EXCEPT ![SrcOf[t]] = @ + Amount[t],
                          ![DstOf[t]] = @ - (credited[t] * Amount[t])]
    /\ decision' = __DECISION__
    /\ UNCHANGED << uses, msgs, votes >>

NextC == Next \/ \E t \in Transfers : Restore(t)
SpecC == Init /\ [][NextC]_vars
====
'''
DECISIONS = {"retract": '[decision EXCEPT ![t] = "None"]', "keep": "decision"}
INVARIANTS = ["TypeOK", "LockOwnerCoherence", "DecisionBeforeEffect", "CreditCounterCoherence", "SpentWitness",
              "Atomicity", "NoDoubleSpend", "NoDoubleCredit", "NoReceiptReplay", "QuorumRequired", "Conservation"]
ACTIONS = ["DecisionStable", "TerminalStable"]


def classify(rc, text, name, action):
    if rc == 0 and "Model checking completed. No error has been found" in text:
        return "HOLDS"
    marker = f"Action property {name} is violated" if action else f"Invariant {name} is violated"
    if rc in (12, 13) and marker in text:
        return "VIOLATED"
    return "ERROR"


def tlc(work, module, cfg, jar, seconds):
    (work / f"{module}.cfg").write_text(cfg)
    cmd = ["java", "-Xmx1500m", "-cp", str(jar), "tlc2.TLC", "-deadlock", "-workers", "1",
           "-config", module + ".cfg", module + ".tla"]
    try:
        done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=seconds)
        rc, text = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        rc, text = None, "TIMEOUT"
    (work / "tlc.log").write_text(text)
    states = re.findall(r"(\d+) states generated, (\d+) distinct states found", text.replace(",", "").replace("generated ", "generated, "))
    return rc, text, (states[-1][1] if states else "")


def prepare(out, name, variant):
    work = out / variant / name
    work.mkdir(parents=True)
    for source in ("CrossShardCommitV2.tla", "MC.tla"):
        shutil.copy(MODEL / source, work)
    if variant != "frozen":
        (work / "Compensation.tla").write_text(COMPENSATION.replace("__DECISION__", DECISIONS[variant]))
    return work


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--jar", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=300)
    args = parser.parse_args()
    if digest(args.jar) != JAR_SHA256:
        parser.error("JAR incorrecto")
    args.output.mkdir(parents=True, exist_ok=False)
    jar = args.jar.resolve()
    constants = (MODEL / "correct_shared.cfg").read_text().split("SPECIFICATION")[0]
    rows = []
    for variant in ("frozen", "retract", "keep"):
        spec, base = ("Spec", "MC") if variant == "frozen" else ("SpecC", "Compensation")
        for name in INVARIANTS + ACTIONS:
            work = prepare(args.output, name, variant)
            action = name in ACTIONS
            cfg = f"{constants}SPECIFICATION {spec}\n{'PROPERTY' if action else 'INVARIANT'} {name}\n"
            rc, text, states = tlc(work, base, cfg, jar, args.seconds)
            rows.append(dict(variant=variant, kind="property", case=name, outcome=classify(rc, text, name, action), distinct_states=states))
        for row in csv.DictReader(HISTORIES.read_text().splitlines(), delimiter="\t"):
            work = prepare(args.output, "history_" + row["scenario"], variant)
            trace = "<<" + ", ".join("<<" + ", ".join(str(v).upper() for v in pair) + ">>" for pair in checkpoints(row)) + ">>"
            module = OBSERVER.replace("__TRACE__", trace)
            if variant != "frozen":
                module = module.replace("EXTENDS MC,", "EXTENDS Compensation,").replace("/\\ Next\n", "/\\ NextC\n")
                if "NextC" not in module:
                    raise ValueError("No se sustituyo Next en el observador")
            (work / "Effects.tla").write_text(module)
            cfg = f"{constants}SPECIFICATION ObsSpec\nINVARIANT NotComplete\n"
            rc, text, states = tlc(work, "Effects", cfg, jar, args.seconds)
            outcome = {"HOLDS": "REJECTED", "VIOLATED": "ADMITTED"}.get(classify(rc, text, "NotComplete", False), "ERROR")
            rows.append(dict(variant=variant, kind="history", case=row["scenario"], outcome=outcome, distinct_states=states))
    with (args.output / "compensation.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows, indent=1))
    return int(any(r["outcome"] == "ERROR" for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())

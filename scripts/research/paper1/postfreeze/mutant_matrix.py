"""Matriz mutante por propiedad para los cinco mutantes TLC de RQ2.

Cada celda ejecuta TLC con una sola propiedad. Se cubren los bounds que uso la campana V1
(las cinco CFG versionadas fijan dos shards, una transferencia y dos validadores) y los bounds
del perfil medium que declaraba el protocolo. No modifica ni reemplaza resultados historicos.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from compensation import JAR_SHA256, classify, tlc  # noqa: E402
from pilots import digest  # noqa: E402

PROPERTIES = ["NoReceiptReplay", "DestinationCreditRequiresValidReceipt", "DecisionConsistency",
              "EventuallyReleasedAfterTimeout", "QuorumRequired", "NoValueLossAtTermination",
              "TerminalStateIrreversibility"]
MEDIUM = {"Shards": "{s1, s2, s3}", "Transfers": "{t1, t2}", "Validators": "{v1, v2, v3}",
          "Quorum": "2", "ReceiptCopies": "2"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--jar", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=300)
    args = parser.parse_args()
    if digest(args.jar) != JAR_SHA256:
        parser.error("JAR incorrecto")
    args.output.mkdir(parents=True, exist_ok=False)
    cases = json.loads((ROOT / "experiments/paper1/cases.json").read_text(encoding="utf-8"))
    rows = []
    mutants = [m for group in cases.values() if isinstance(group, list) for m in group
               if isinstance(m, dict) and m.get("tool") == "tlc" and "mutants" in str(m.get("model"))]
    if len(mutants) != 5:
        raise ValueError("Se esperaban cinco mutantes TLC")
    for mutant in mutants:
        model, config = ROOT / mutant["model"], ROOT / mutant["configuration"]
        text = config.read_text(encoding="utf-8")
        executed = re.findall(r"^INVARIANT\s+(\w+)", text, re.M)
        constants = text.split("SPECIFICATION")[0]
        medium = constants
        for key, value in MEDIUM.items():
            medium = re.sub(rf"(?m)^(\s*{key} = ).*$", lambda m, v=value: m.group(1) + v, medium)
        for bounds, block in (("campaign", constants), ("medium", medium)):
            for name in PROPERTIES:
                work = args.output / bounds / mutant["id"] / name
                work.mkdir(parents=True)
                shutil.copy(model, work)
                rc, out, states = tlc(work, model.stem, f"{block}SPECIFICATION Spec\nINVARIANT {name}\n",
                                      args.jar.resolve(), args.seconds)
                rows.append(dict(bounds=bounds, mutant=mutant["id"], property=name, outcome=classify(rc, out, name, False),
                                 distinct_states=states, designated=name == mutant["expected_property"],
                                 checked_in_campaign=name in executed))
    with (args.output / "mutant_matrix.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    mismatched = sorted({r["mutant"] for r in rows if r["designated"] != r["checked_in_campaign"]})
    print(json.dumps({"cells": len(rows), "errors": sum(r["outcome"] == "ERROR" for r in rows),
                      "designated_differs_from_executed": mismatched}, indent=1))
    return int(any(r["outcome"] == "ERROR" for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())

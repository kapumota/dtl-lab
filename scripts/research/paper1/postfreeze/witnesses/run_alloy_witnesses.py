#!/usr/bin/env python3
"""Testigos de alcanzabilidad para el modelo Alloy CrossShardCommit.als.

Uso
  python3 run_alloy_witnesses.py --als ../../specs/alloy/CrossShardCommit.als \
      --jar .formal-tools/alloy/6.2.0/alloy.jar --out alloy_witness_results.csv

Se construye una copia temporal del modelo, sin comandos check y con un comando
run por testigo. El modelo congelado no se modifica. Un testigo SAT significa que
el predicado es alcanzable en el alcance dado. UNSAT significa inalcanzable.
"""
import os
import time
import argparse, csv, re, subprocess, sys, tempfile, shutil, json
from pathlib import Path

SCOPE = ("for exactly 7 State, exactly 2 Transfer, exactly 2 Shard, "
         "exactly 3 Validator, exactly 4 Receipt, exactly 20 Message")

# (id, propiedad, descripcion, cuerpo, esperado)
W = [
 ("WA01","P1","receipt consumed once",
  "some s: State, r: Receipt | s.receiptUseCount[r] = OneUse","SAT"),
 ("WA02","P1","second ready copy pending after consumption",
  "some s: State, r1, r2: Receipt | r1 != r2 and r1.owner = r2.owner and "
  "s.receiptUseCount[r1] = OneUse and some m: s.messages | "
  "m.kind = ReceiptMessage and m.receipt = r2","SAT"),
 ("WA03","P2","destination credited",
  "some s: State | some s.destinationCredit","SAT"),
 ("WA04","P3","transfer committed",
  "some s: State, t: Transfer | s.status[t] = Committed","SAT"),
 ("WA05","P4","transfer aborted",
  "some s: State, t: Transfer | s.status[t] = Aborted","SAT"),
 ("WA06","P5","committed with quorum",
  "some s: State, t: Transfer | s.status[t] = Committed and #s.votes[t] >= 2","SAT"),
 ("WA07","P5","prepared, credited, one vote below quorum",
  "some s: State, t: Transfer | s.status[t] = Prepared and "
  "t in s.destinationCredit and #s.votes[t] = 1","SAT"),
 ("WA08","P6","committed with credit",
  "some s: State, t: Transfer | s.status[t] = Committed and "
  "t in s.destinationCredit","SAT"),
 ("WA09","P6","aborted with release",
  "some s: State, t: Transfer | s.status[t] = Aborted and t in s.fundsReleased","SAT"),
 ("WA10","P7","committed status persisted across a step",
  "some s: State - last, t: Transfer | s.status[t] = Committed and "
  "s.next.status[t] = Committed","SAT"),
 ("WA11","P7","aborted status persisted across a step",
  "some s: State - last, t: Transfer | s.status[t] = Aborted and "
  "s.next.status[t] = Aborted","SAT"),
 ("WA12","concurr.","one session decided, another locked",
  "some s: State, t1, t2: Transfer | t1 != t2 and "
  "s.status[t1] in Committed + Aborted and s.status[t2] = Locked","SAT"),
 ("WA13","P1","receipt use count reaches ManyUses (no action assigns it)",
  "some s: State, r: Receipt | s.receiptUseCount[r] = ManyUses","UNSAT"),
]

def build(als_text,cases=W):
    keep = [l for l in als_text.splitlines() if not l.lstrip().startswith("check ")]
    runs = [f"pred {wid} {{ {body} }}\nrun {wid} {SCOPE}" for wid,_,_,body,_ in cases]
    return "\n".join(keep) + "\n\n// Testigos de alcanzabilidad\n" + "\n".join(runs) + "\n"

def quorum_model(src):
    # Sólo la guarda de commit y su obligación cambian. StaticTopology se conserva.
    guard = "#s.votes[t] >= 2"
    if src.count(guard) != 2:
        raise ValueError("Cambió el modelo base de quorum")
    return src.replace(guard,"#s.votes[t] >= 3")

def read_receipt(path, ids):
    if not path.is_file(): return {}
    try:
        commands = json.loads(path.read_text())["commands"]
    except (ValueError, KeyError, TypeError):
        return {}
    if not isinstance(commands,dict): return {}
    outcomes = {}
    for wid in ids:
        row = commands.get(wid,{})
        if not isinstance(row,dict) or row.get("name") != wid or row.get("type") != "run": continue
        sols = row.get("solution",[])
        if isinstance(sols,list): outcomes[wid] = "SAT" if sols else "UNSAT"
    return outcomes

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--als", required=True); ap.add_argument("--jar", required=True)
    ap.add_argument("--out", default="alloy_witness_results.csv")
    ap.add_argument("--keep-logs", nargs="?", const="alloy_witness_logs", metavar="DIR",
                    help="Preserve Alloy output, complete generated model, and solver artifacts")
    ap.add_argument("--quorum-three", action="store_true")
    ap.add_argument("--model-only",type=Path)
    a = ap.parse_args()
    if Path(a.out).exists() or (a.keep_logs and Path(a.keep_logs).exists()):
        ap.error("La salida y el directorio de logs deben ser nuevos")
    work = Path(tempfile.mkdtemp(prefix="dtl_alloy_"))
    src = work / "CrossShardCommitWitness.als"
    # El nombre del modulo debe coincidir con el archivo
    text = Path(a.als).read_text().replace("module CrossShardCommit",
                                           "module CrossShardCommitWitness", 1)
    cases = W
    if a.quorum_three:
        text = quorum_model(text)
        cases = [("WA04","P3","commit alcanzable",W[3][3],"SAT"),
                 ("WA06","P5","commit con al menos tres votos",W[5][3].replace(">= 2",">= 3"),"SAT"),
                 ("WA14","P5","commit con menos de tres votos","some s: State, t: Transfer | s.status[t] = Committed and #s.votes[t] < 3","UNSAT")]
    src.write_text(build(text,cases).replace("exactly 7 State","exactly 10 State").replace("exactly 2 Shard","exactly 3 Shard") if a.quorum_three else build(text,cases))
    if a.model_only:
        with a.model_only.open("x") as output: output.write(src.read_text())
        shutil.rmtree(work)
        return
    started=time.monotonic()
    cmd=["java","-jar",str(Path(a.jar).resolve()),"exec","-c","*","-f","-t","json","--solver","sat4j",
                            "-o",str(work/"out"),str(src)]
    try:
        p = subprocess.run(cmd,capture_output=True,text=True,timeout=3600)
        out = (p.stdout or "") + "\n" + (p.stderr or "")
        exitcode = p.returncode
        stdout,stderr=p.stdout,p.stderr
    except subprocess.TimeoutExpired as exc:
        out = f"Alloy TIMEOUT after {exc.timeout}s: {exc}"
        exitcode = -1
        stdout=(exc.stdout or b"").decode(errors="replace")
        stderr=(exc.stderr or b"").decode(errors="replace")
    obs = {}
    if exitcode == 0:
        obs = read_receipt(work/"out"/"receipt.json", [case[0] for case in cases])
    log_dir = Path(a.keep_logs).resolve() if a.keep_logs else None
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir/"stdout").write_text(stdout or "")
        (log_dir/"stderr").write_text(stderr or "")
        (log_dir / "alloy-exec.log").write_text(out)
        shutil.copy2(src, log_dir / src.name)
        (log_dir / "run-metadata.json").write_text(json.dumps({
            "argv":cmd, "seconds":time.monotonic()-started, "timeout":3600, "process_exit_code": None if exitcode==-1 else exitcode, "scope": SCOPE.replace("7 State","10 State").replace("2 Shard","3 Shard") if a.quorum_three else SCOPE,
            "jar": str(Path(a.jar).resolve())}, indent=2, sort_keys=True) + "\n")
        output_dir = work / "out"
        if output_dir.exists():
            if output_dir.is_dir(): shutil.copytree(output_dir, log_dir / "solver-output", dirs_exist_ok=True)
            else: shutil.copy2(output_dir, log_dir / "solver-output.txt")
    rows, bad = [], 0
    for wid,prop,desc,_,exp in cases:
        o = obs.get(wid,"TIMEOUT" if exitcode == -1 else "ERROR"); ok = "MATCH" if o == exp else "MISMATCH"
        bad += ok != "MATCH"
        rows.append(dict(witness=wid, property=prop, predicate=desc,
                         expected=exp, observed=o, verdict=ok, log=os.path.relpath(log_dir/"alloy-exec.log",Path(a.out).resolve().parent) if log_dir else ""))
        print(f"{wid} {prop:8} esperado={exp:5} observado={o:5} {ok}  {desc}")
    if any(r["observed"]=="ERROR" for r in rows): print(out[-2000:], file=sys.stderr)
    with open(a.out,"w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"\n{len(rows)} corridas, {bad} discrepancias. CSV en {a.out}")
    shutil.rmtree(work, ignore_errors=True)
    if log_dir: print(f"Full Alloy logs/model/results: {log_dir}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()

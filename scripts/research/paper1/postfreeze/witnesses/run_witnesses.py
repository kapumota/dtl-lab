#!/usr/bin/env python3
"""Ejecuta los testigos de alcanzabilidad con TLC y emite un CSV.

Uso
  python3 run_witnesses.py --spec-dir ../../specs/tla \
      --jar .formal-tools/tla/1.7.4/tla2tools.jar --out witness_results.csv

Un testigo REACHED significa que TLC encontro contraejemplo a NotReach_Wxx.
Un testigo UNREACHABLE significa que TLC termino sin error.
La columna verdict compara lo observado con lo esperado.
"""
import os
import time
import argparse, csv, re, shutil, subprocess, sys, tempfile, json
from pathlib import Path

# Perfiles tomados de experiments/paper1/execution-profiles.json (commit 2d74dc51).
# Los perfiles RQ1 de TLC fuerzan delayed_copies=[] y enable_timeout=False
# (scripts/experiments/scientific_executor.py, resolve_tlc_profile).
BASE = dict(Shards="{s1, s2}", Transfers="{t1}", Validators="{v1, v2}",
            Quorum="2", ReceiptCopies="1", DelayedCopies="{}",
            EnableTimeout="FALSE")

PROFILES = {
    # Exactos de la campana RQ1/RQ4 (large se omite, agota el limite de 1800 s)
    "V1_SMALL":   dict(),
    "V1_MEDIUM":  dict(Shards="{s1, s2, s3}", Transfers="{t1, t2}",
                       Validators="{v1, v2, v3}", ReceiptCopies="2"),
    # Exacto de RQ4-TLC-FAULT-TIMEOUT
    "RQ4_TIMEOUT": dict(Shards="{s1, s2, s3}", Transfers="{t1, t2}",
                        Validators="{v1, v2, v3}", ReceiptCopies="2",
                        DelayedCopies="{1}", EnableTimeout="TRUE"),
    # Contrafactual. V1_SMALL con timeout habilitado
    "SMALL_TO":   dict(EnableTimeout="TRUE"),
}

# Predicciones por reglas estructurales, escritas antes de ejecutar.
WITNESSES = {
    "W01": "P1", "W02": "P1", "W03": "P2", "W04": "P3", "W05": "P4",
    "W06": "P5", "W07": "P5", "W08": "P6", "W09": "P6", "W10": "P7",
    "W11": "P7", "W12": "concurr.", "W13": "retraso",
}

def predict(wid, prof):
    c = dict(BASE); c.update(PROFILES[prof])
    timeout = c["EnableTimeout"] == "TRUE"
    copies = int(c["ReceiptCopies"])
    ntrans = c["Transfers"].count("t")
    delayed = c["DelayedCopies"] != "{}"
    need = {
        "W02": copies >= 2,
        "W05": timeout, "W09": timeout, "W11": timeout,
        "W12": ntrans >= 2,
        "W13": delayed,
    }
    return "REACHED" if need.get(wid, True) else "UNREACHABLE"

PLAN = [(w, WITNESSES[w], p, predict(w, p))
        for p in PROFILES for w in WITNESSES]

def cfg_text(profile, wid):
    c = dict(BASE); c.update(PROFILES[profile])
    consts = "\n".join(f"    {k} = {v}" for k, v in c.items())
    return (f"CONSTANTS\n{consts}\n\nSPECIFICATION Spec\n\n"
            f"INVARIANT TypeOK\nINVARIANT NotReach_{wid}\n")

def run(jar, work, wid, profile, workers, timeout=1800):
    cfg = work / f"{wid}_{profile}.cfg"
    cfg.write_text(cfg_text(profile, wid))
    meta = work / f"states_{wid}_{profile}"
    cmd = ["java", "-cp", str(jar), "tlc2.TLC", "-deadlock", "-config", str(cfg),
           "-workers", str(workers), "-metadir", str(meta),
           "CrossShardCommitWitness.tla"]
    started = time.monotonic()
    (work/"command.json").write_text(json.dumps(dict(argv=cmd, timeout=timeout)))
    try:
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout)
        (work / "exit_code").write_text(str(p.returncode))
        (work / "stdout").write_text(p.stdout or "")
        (work / "stderr").write_text(p.stderr or "")
        out = (p.stdout or "") + "\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as exc:
        out = f"TLC TIMEOUT after {exc.timeout}s: {exc}"
        (work / "exit_code").write_text("TIMEOUT")
        for label in ("stdout","stderr"):
            data = getattr(exc,label) or b""
            (work / label).write_bytes(data if isinstance(data,bytes) else data.encode())
        (work/"duration").write_text(str(time.monotonic()-started))
        return "TIMEOUT", "", out
    except OSError as exc:
        (work/"duration").write_text(str(time.monotonic()-started))
        (work/"exit_code").write_text("NOT_STARTED")
        (work/"stdout").write_text("")
        (work/"stderr").write_text(str(exc))
        return "ERROR", "", str(exc)
    (work/"duration").write_text(str(time.monotonic()-started))
    if p.returncode == 12 and re.search(rf"Invariant NotReach_{wid} is violated", out):
        depth = len(re.findall(r"^State \d+:", out, re.M))
        return "REACHED", depth, out
    # Important: a nonzero exit MUST NOT be silently classified as UNREACHABLE.
    if p.returncode == 0 and "No error has been found" in out:
        return "UNREACHABLE", "", out
    return "ERROR", "", out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec-dir", required=True)
    ap.add_argument("--jar", required=True)
    ap.add_argument("--out", default="witness_results.csv")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--keep-logs", nargs="?", const="witness_logs", metavar="DIR",
                    help="Preserve full TLC stdout and task .cfg for every witness")
    ap.add_argument("--profile", choices=PROFILES)
    ap.add_argument("--witness", choices=WITNESSES, action="append")
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()
    if Path(a.out).exists() or (a.keep_logs and Path(a.keep_logs).exists()):
        ap.error("La salida y el directorio de logs deben ser nuevos")
    here = Path(__file__).resolve().parent
    work = Path(tempfile.mkdtemp(prefix="dtl_witness_"))
    shutil.copy(Path(a.spec_dir) / "CrossShardCommit.tla", work)
    shutil.copy(here / "CrossShardCommitWitness.tla", work)
    log_dir = Path(a.keep_logs).resolve() if a.keep_logs else None
    if log_dir: log_dir.mkdir(parents=True, exist_ok=True)
    rows, bad = [], 0
    for wid, prop, prof, exp in PLAN:
        if (a.profile and a.profile != prof) or (a.witness and wid not in a.witness):
            continue
        obs, depth, out = run(Path(a.jar).resolve(), work, wid, prof, a.workers,a.timeout)
        ok = "MATCH" if obs == exp else "MISMATCH"
        if log_dir:
            stem = f"{prof}_{wid}"
            for key in ("exit_code","stdout","stderr","duration","command.json"):
                shutil.copyfile(work/key, log_dir/f"{stem}.{key}")
            (log_dir / f"{stem}.log").write_text(out)
            shutil.copy2(work / f"{wid}_{prof}.cfg", log_dir / f"{stem}.cfg")
            (log_dir / f"{stem}.meta.json").write_text(json.dumps({
                "witness": wid, "profile": prof, "expected": exp,
                "observed": obs, "verdict": ok, "trace_states": depth},
                indent=2, sort_keys=True) + "\n")
        bad += ok != "MATCH"
        rows.append(dict(witness=wid, property=prop, profile=prof,
                         expected=exp, observed=obs,
                         trace_states=depth, verdict=ok, log=os.path.relpath(log_dir/f"{prof}_{wid}.log",Path(a.out).resolve().parent) if log_dir else ""))
        print(f"{wid} {prop:8} {prof:6} esperado={exp:11} observado={obs:11} {ok}")
        if obs == "ERROR":
            print(out[-1500:], file=sys.stderr)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"\n{len(rows)} corridas, {bad} discrepancias. CSV en {a.out}")
    shutil.rmtree(work, ignore_errors=True)
    if log_dir: print(f"Full TLC logs/configurations: {log_dir}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()

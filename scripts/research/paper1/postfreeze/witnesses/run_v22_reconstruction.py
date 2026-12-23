#!/usr/bin/env python3
"""Reconstruccion publica de la matriz V2.2 (mutante por propiedad).

No reproduce las 52 ejecuciones originales, cuyos registros no estan disponibles.
Ejecuta TLC una vez por celda de matrix.csv, con una sola propiedad por corrida,
y compara K (contraejemplo) o S (sin contraejemplo) con la matriz publicada.
Tambien ejecuta los casos correct_*, live_shared y reach_*.

Uso
  python3 run_v22_reconstruction.py --v22-dir specs/tla/research/paper1_v2_2 \
      --jar .formal-tools/tla/1.7.4/tla2tools.jar --out v22_reconstruction.csv
"""
import os
import time
import argparse, csv, re, shutil, subprocess, sys, tempfile, json
from pathlib import Path

INV = ["Atomicity","NoDoubleSpend","NoDoubleCredit","NoReceiptReplay","QuorumRequired","Conservation"]
PROP = ["DecisionStable","TerminalStable"]
ORDER = INV + PROP

def head(cfg_text):
    """Constantes de un cfg, sin INVARIANT ni PROPERTY."""
    out=[]
    for l in cfg_text.splitlines():
        if l.startswith(("INVARIANT","PROPERTY","SPECIFICATION")): continue
        out.append(l)
    return "\n".join(out).rstrip()+"\n"

def tlc(jar, work, cfg, tag, timeout):
    m = work/f"m_{tag}"
    cmd = ["java","-XX:+UseParallelGC","-cp",str(jar),"tlc2.TLC","-config",str(cfg),
                        "-deadlock","-workers","1","-metadir",str(m),"MC.tla"]
    (work/f"{tag}.command.json").write_text(json.dumps(cmd))
    p = subprocess.run(cmd,cwd=work,capture_output=True,text=True,timeout=timeout)
    (work/f"{tag}.stdout").write_text(p.stdout or "")
    (work/f"{tag}.stderr").write_text(p.stderr or "")
    return (p.stdout or "") + (p.stderr or ""), p.returncode

def classify(out, name=None, returncode=None):
    """Distinguish known property violations from executable/tool errors.

    TLC may use a nonzero process exit for a legitimate counterexample;
    recognizing a *specific* violated property therefore precedes the exit
    status check. A fatal tool error must never count as an S result.
    """
    mi = re.search(r"Invariant (\w+) is violated", out)
    if mi:
        return "K" if name is None or mi.group(1) == name else f"OTRO:{mi.group(1)}"
    # TLC's wording varies between state/action/temporal property checkers.
    mp = re.search(r"(?:Action|Temporal) propert(?:y|ies)\s+(\w+)\s+is violated", out)
    if mp:
        return "K" if name is None or mp.group(1) == name else f"OTRO:{mp.group(1)}"
    if returncode not in (None, 0):
        return "ERROR"
    if "Model checking completed. No error has been found" in out:
        return "S"
    return "ERROR"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--v22-dir",required=True); ap.add_argument("--jar",required=True)
    ap.add_argument("--out",default="v22_reconstruction.csv"); ap.add_argument("--timeout",type=int,default=900)
    ap.add_argument("--keep-logs", nargs="?", const="v22_logs", metavar="DIR",
                    help="Archive full TLC output and exact generated CFG per case")
    a=ap.parse_args()
    if Path(a.out).exists() or (a.keep_logs and Path(a.keep_logs).exists()):
        ap.error("La salida y el directorio de logs deben ser nuevos")
    src=Path(a.v22_dir); jar=Path(a.jar).resolve()
    work=Path(tempfile.mkdtemp(prefix="dtl_v22_"))
    for f in list(src.glob("*.tla"))+list(src.glob("*.cfg")): shutil.copy(f,work)
    matrix={r["mutant"]:r for r in csv.DictReader(open(src/"matrix.csv"))}
    rows=[]; bad=0
    logdir=Path(a.keep_logs).resolve() if a.keep_logs else None
    if logdir: logdir.mkdir(parents=True,exist_ok=True)
    def execute(cfg, tag, prop=None):
        started=time.monotonic()
        try:
            output, rc = tlc(jar,work,cfg,tag,a.timeout)
            obs=classify(output,prop,rc)
        except (subprocess.TimeoutExpired,OSError) as exc:
            output=f"TLC EXECUTION ERROR: {exc}"
            rc=None
            obs="TIMEOUT" if isinstance(exc,subprocess.TimeoutExpired) else "ERROR"
            if obs=="TIMEOUT":
                for stream in ("stdout","stderr"):
                    (work/f"{tag}.{stream}").write_bytes(getattr(exc,stream) or b"")
        if logdir:
            for stream in ("stdout","stderr","command.json"):
                path = work/f"{tag}.{stream}"
                if path.exists(): shutil.copy2(path,logdir/path.name)
            (logdir/f"{tag}.log").write_text(output)
            shutil.copy2(cfg,logdir/f"{tag}.cfg")
            (logdir/f"{tag}.json").write_text(json.dumps({
                "seconds":time.monotonic()-started,"timeout":a.timeout,"case":tag,"property":prop,"observed":obs,"exit_code":rc,
                "error":obs=="ERROR"
            },indent=2,sort_keys=True)+"\n")
        return obs
    def log(case,prop,exp,obs):
        nonlocal bad
        v = "NA" if exp=="" else ("MATCH" if obs==exp else "MISMATCH")
        bad += v=="MISMATCH" or obs in {"ERROR","TIMEOUT"} or (not exp and obs!="S")
        tag = case[4:]+"_"+prop if case.startswith("mut_") else case[6:] if case.startswith("reach_") else case
        rows.append(dict(case=case,property=prop,expected=exp,observed=obs,verdict=v,log=os.path.relpath(logdir/f"{tag}.log",Path(a.out).resolve().parent) if logdir else ""))
        print(f"{case:22} {prop:16} esperado={exp or '-':3} observado={obs:10} {v}",flush=True)
    # mutantes por propiedad
    for mut,exp in matrix.items():
        base=(work/f"mut_{mut}.cfg").read_text(); h=head(base)
        for prop in ORDER:
            kind="INVARIANT" if prop in INV else "PROPERTY"
            cfg=work/f"c_{mut}_{prop}.cfg"
            cfg.write_text(h+f"SPECIFICATION Spec\nINVARIANT TypeOK\n{kind} {prop}\n")
            obs=execute(cfg,f"{mut}_{prop}",prop)
            log(f"mut_{mut}",prop,exp[prop],obs)
    # correctos: todas las propiedades del cfg original, se espera S
    for c in ("correct_disjoint","correct_shared"):
        obs=execute(work/f"{c}.cfg",c); log(c,"todas","S",obs)
    # vivacidad: sin expectativa publicada
    obs=execute(work/"live_shared.cfg","live_shared"); log("live_shared","Termination+NoPermanentLock","",obs)
    # alcanzabilidad: el invariante ReachX es la negacion del predicado, se espera K
    for c in ("ReachAbort","ReachCommit","ReachContention","ReachPartialApplication"):
        obs=execute(work/f"reach_{c}.cfg",c,c); log(f"reach_{c}","witness","K",obs)
    with open(a.out,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"\n{len(rows)} casos, {bad} discrepancias. CSV en {a.out}")
    if logdir: print(f"TLC outputs/configurations preserved in {logdir}")
    shutil.rmtree(work,ignore_errors=True)
    sys.exit(1 if bad else 0)
if __name__=="__main__": main()

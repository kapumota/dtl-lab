"""Censo de propiedades y mutacion de reinicio. Ver PROTOCOLO.md."""
import csv, glob, json, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
EX, JARS, OUT, LIMIT = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), int(sys.argv[4])
KW = r"CONSTANTS?|INIT|NEXT|SPECIFICATION|INVARIANTS?|PROPERT(?:Y|IES)|SYMMETRY|VIEW|CONSTRAINTS?|ACTION_CONSTRAINTS?|CHECK_DEADLOCK|ALIAS|POSTCONDITION"
NL = {"INVARIANTS": "INVARIANT", "PROPERTIES": "PROPERTY"}

def strip(t):
    return re.sub(r"\\\*[^\n]*", "", re.sub(r"\(\*.*?\*\)", " ", t, flags=re.S))

def sections(cfg):
    parts = re.split(rf"\b({KW})\b", strip(cfg)); d = {}
    for k, v in zip(parts[1::2], parts[2::2]):
        d.setdefault(NL.get(k, k), []).extend(v.split())
    return d

def definition(dirp, module, name, seen=None):
    seen = set() if seen is None else seen
    f = dirp / f"{module}.tla"
    if module in seen or not f.exists(): return None
    seen.add(module); t = strip(f.read_text(errors="replace"))
    m = re.search(rf"^[ \t]*{re.escape(name)}[ \t]*==(.*?)(?=^[ \t]*(?:LOCAL[ \t]+)?\w+(?:\([^)\n]*\))?[ \t]*==|^[ \t]*(?:THEOREM|LEMMA|COROLLARY|ASSUME|VARIABLES?|CONSTANTS?|INSTANCE)\b|^-{{4,}}|^={{4,}}|\Z)", t, re.S | re.M)
    if m:
        col = m.start(1) - (t.rfind('\n', 0, m.start(1)) + 1)
        return (' ' * col + m[1]).rstrip()
    e = re.search(r"EXTENDS\s+(\w+(?:\s*,\s*\w+)*)", t)
    for x in re.findall(r"\w+", e[1]) if e else []:
        r = definition(dirp, x, name, seen)
        if r: return r
    return None

def kind(dirp, module, name):
    d = definition(dirp, module, name)
    if d is None: return "unresolved"
    if re.search(r"!\w*(Spec|spec)\w*", d): return "refinement"
    act = bool(re.search(r"\[\]\s*\[", d)); live = bool(re.search(r"<>|~>|WF_|SF_", d))
    if act: return "action+liveness" if live else "action"
    if live: return "liveness"
    return "state" if "[]" in d else "other"

def run(work, mod, extra=()):
    cmd = ["java", "-Xmx1200m", "-cp", JARS, "tlc2.TLC", "-workers", "1", "-metadir", str(work / "st"), "-config", mod + ".cfg", *extra, mod + ".tla"]
    try:
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=LIMIT, errors="replace"); rc, o = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired: rc, o = -1, ""
    (work / (mod + ".log")).write_text(o)
    n = re.findall(r"([\d,]+) distinct states found", o)
    return rc, (n[-1].replace(",", "") if n else ""), o

def describe(spec, tla, model):
    dirp, mod = (EX / tla).parent, Path(tla).stem; cfg = (EX / model["path"]).read_text(errors="replace"); s = sections(cfg)
    props = s.get("PROPERTY", [])
    return dirp, mod, cfg, s, dict(spec=spec, module=mod, config=Path(model["path"]).name, invariants=len(s.get("INVARIANT", [])), properties=" ".join(props), kinds=" ".join(kind(dirp, mod, p) for p in props), status="", base_distinct="", mutant_distinct="", reset_preexists="", detected="", violated="", n_init="")

def job(item):
    i, spec, tla, model = item
    try:
        dirp, mod, cfg, s, row = describe(spec, tla, model)
        SP = r"\[\]\s*\[(.*?)\]_\s*(<<.*?>>|\w+|\([^()]*\))"
        outer = ""
        if s.get("SPECIFICATION"):
            d = definition(dirp, mod, s["SPECIFICATION"][0]) or ""
            if not re.search(SP, d, re.S):
                for x in dict.fromkeys(re.findall(r"\b[A-Za-z_]\w*\b", d)):
                    y = definition(dirp, mod, x)
                    if y and re.search(SP, y, re.S): outer, d = re.sub(rf"\b{x}\b", "RstInner", d), y; break
            m = re.search(SP, d, re.S); ini = re.match(r"\s*(?:/\\\s*)?(\w+)\s*/\\", d)
            if not (m and ini): row["status"] = "unsupported_spec"; return row
            I, V = ini[1], m[2]; col = m.start(1) - (d.rfind("\n", 0, m.start(1)) + 1); N = " " * col + m[1]
            body = d[:m.start()] + f"[][RstNext \\/ RstStep]_{V}" + d[m.end():]
        elif s.get("INIT") and s.get("NEXT"):
            t = strip((EX / tla).read_text(errors="replace")); vs = re.search(r"^[ \t]*VARIABLES?\s+(\w+(?:\s*,\s*\w+)*)", t, re.M)
            if not vs: row["status"] = "unsupported_spec"; return row
            I, N, V = s["INIT"][0], s["NEXT"][0], "<<" + vs[1] + ">>"; body = f"{I} /\\ [][RstNext \\/ RstStep]_{V}"
        else: row["status"] = "unsupported_spec"; return row
        w = OUT / f"{i:03d}_{mod}"
        shutil.copytree(dirp, w, ignore=shutil.ignore_patterns("*.pdf", "*.png", "*.toolbox", "states"))
        if not (w / "TLAPS.tla").exists(): shutil.copy(Path(__file__).parent / "TLAPS.tla", w)
        c = strip(cfg); tok = re.split(rf"\b({KW})\b", c); keep = pre = tok[0]
        for k, v in zip(tok[1::2], tok[2::2]):
            if k not in ("SPECIFICATION", "INIT", "NEXT"):
                keep += k + v
                if not k.startswith(("INVARIANT", "PROPERT")): pre += k + v
        (w / "RstBase.tla").write_text(f"---- MODULE RstBase ----\nEXTENDS {mod}\n====\n"); (w / "RstBase.cfg").write_text(cfg)
        (w / "RstInit.tla").write_text(f"---- MODULE RstInit ----\nEXTENDS {mod}\nRstI == {I} /\\ [][FALSE]_{V}\n====\n")
        (w / "RstInit.cfg").write_text(re.sub(r"CHECK_DEADLOCK\s+\w+", "", re.sub(r"\bALIAS\s+\w+", "", pre)) + "\nSPECIFICATION RstI\nCHECK_DEADLOCK FALSE\n")
        def enum():
            run(w, "RstInit", ["-dump", "inits"]); f = w / "inits.dump"
            return [x.strip() for x in re.split(r"(?m)^State \d+:.*$", f.read_text()) if x.strip()] if f.exists() else []
        rc, row["base_distinct"], o = run(w, "RstBase")
        if rc != 0: row["status"] = f"base_rc{rc}"; return row
        inits = enum()
        if not inits: row["status"] = "init_enum_failed"; return row
        if len(inits) > 500: row["status"] = "too_many_init"; return row
        prime = lambda st: "\n".join("       " + re.sub(r"^/\\ (\w+) = ", r"/\\ \1' = ", l) for l in (st if st.startswith("/\\") else "/\\ " + st).split("\n"))
        step = "\n".join("    \\/\n" + prime(st) for st in inits)
        alltext = " ".join(strip(f.read_text(errors="replace")) for f in w.glob("*.tla"))
        rhs = " ".join(re.findall(r"(?:=|<-)\s*(\{[^}]*(?:\}[^\n]*)?|\S+)", c))
        nostr = re.sub(r'"[^"]*"', " ", "\n".join(inits))
        mv = [x for x in dict.fromkeys(re.findall(r"\b[A-Za-z_]\w*\b", nostr)) if re.search(rf"\b{x}\b", c) and not re.search(rf"\b{x}\b\s*==", alltext) and not re.search(rf"CONSTANTS?[^=]*\b{x}\b", alltext) and x not in ("TRUE", "FALSE")]
        decl = ("CONSTANTS " + ", ".join(mv) + "\n") if mv else ""; dcfg = "".join(f"\nCONSTANT {x} = {x}" for x in mv)
        head = lambda n: f"---- MODULE {n} ----\nEXTENDS {mod}, TLC\n{decl}RstStep ==\n{step}\n"
        (w / "RstMut.tla").write_text(head("RstMut") + f"RstNext ==\n{N}\nRstInner ==\n{body}\nRstSpec ==\n{outer or '  RstInner'}\n====\n")
        prop = " /\\ ".join(["TRUE"]); atinit = "\n".join("    \\/\n" + prime(st).replace("' = ", " = ") for st in inits)
        (w / "RstPre.tla").write_text(head("RstPre") + f"RstAt ==\n{atinit}\nRstNever == [][RstAt \\/ ~RstStep]_{V}\n====\n")
        base_spec = "\n".join(f"{k} {s[k][0]}" for k in ("SPECIFICATION", "INIT", "NEXT") if s.get(k))
        (w / "RstMut.cfg").write_text(keep + dcfg + "\nSPECIFICATION RstSpec\n"); (w / "RstPre.cfg").write_text(pre + dcfg + "\n" + base_spec + "\nPROPERTY RstNever\n")
        row["n_init"] = len(inits)
        rc, n, o = run(w, "RstPre"); row["reset_preexists"] = {0: "no", 12: "yes", 13: "yes"}.get(rc, f"rc{rc}")
        rc, row["mutant_distinct"], o = run(w, "RstMut")
        if rc == 0: row["status"], row["detected"] = ("ok" if row["mutant_distinct"] == row["base_distinct"] else "state_mismatch"), "no"
        elif rc in (10, 11, 12, 13): row["status"], row["detected"] = "ok", "yes"; row["violated"] = " ".join(re.findall(r"^Error: (.*(?:violated|reached|equal).*)$", o, re.M))[:140]
        else: row["status"] = f"mutant_rc{rc}"
        return row
    except Exception as e:
        row = dict(spec=spec, module=Path(tla).stem, config=Path(model["path"]).name, invariants="", properties="", kinds="", status=f"script_{type(e).__name__}", base_distinct="", mutant_distinct="", reset_preexists="", detected="", violated=str(e)[:100], n_init=""); return row

items = [(Path(f).parent.name, m["path"], c) for f in sorted(glob.glob(str(EX / "specifications/*/manifest.json"))) for m in json.load(open(f))["modules"] for c in m["models"] if c["mode"] == "exhaustive search" and c["result"] == "success"]
items = [(i, *x) for i, x in enumerate(items)]
sec = lambda r: 10**9 if not re.fullmatch(r"\d+:\d+:\d+", r) else sum(int(x) * y for x, y in zip(r.split(":"), (3600, 60, 1)))
OUT.mkdir(parents=True)
small = [x for x in items if sec(x[3]["runtime"]) <= 20]; ids = {x[0] for x in small}
print("exhaustivos", len(items), "hasta 20 s", len(small), flush=True)
rows = list(ThreadPoolExecutor(2).map(job, small))
for i, a, b, c in items:
    if i not in ids: r = describe(a, b, c)[4]; r["status"] = "too_slow"; rows.append(r)
with open(OUT / "corpus.csv", "w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
print("FIN", flush=True)

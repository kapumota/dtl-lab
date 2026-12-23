"""Elige modulos y configuraciones del corpus. No muestra ni guarda nombres de propiedades.

uso: seleccionar.py CORPUS.csv CARPETA_DE_CLONES SALIDA
Cada clon esta en CARPETA/dueno__repositorio, en el commit de CORPUS.csv, con los .tla y .cfg extraidos.
"""
import csv, random, re, shutil, sys, tempfile, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import undo
SEED, MAX_SPEC, MAX_CFG = 20261216, 20, 5      # cinco candidatas por especificacion, de las que se usan hasta tres
OLD = re.compile(r"(^|/)[^/]*(old|deprecated|obsolete|archive|legacy)[^/]*/", re.I)
TRACE = re.compile(r"trace|validation", re.I)
ONLY = {"DistCompiler/pgo": "systems/"}         # solo los sistemas, no los ejemplos de la herramienta
STD = set("Naturals Integers Reals Sequences FiniteSets Bags TLC TLCExt RealTime Toolbox Json IOUtils SequencesExt FiniteSetsExt Functions Folds Relation Bitwise CSV DyadicRationals Graphs SVG ShiViz BagsExt VectorClocks UndirectedGraphs HTML Combinatorics Randomization TLAPS".split())

def uses(t): return undo.extends(t) + re.findall(r"\bINSTANCE\s+(\w+)", t)

def near(m, d, index):
    """Archivo del modulo m mas cercano a la carpeta d. None si hay empate."""
    c = index.get(m, [])
    if len(c) == 1: return c[0]
    k = sorted((len(set(f.parent.parts) ^ set(d.parts)), str(f), f) for f in c)
    return k[0][2] if k and (len(k) == 1 or k[0][0] < k[1][0]) else None

def view(d, w, index):
    """Copia en w los modulos de d y los que necesitan de otras carpetas. Devuelve lo que falta por modulo."""
    w.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.tla"): shutil.copy(f, w)
    lost = {}
    todo = [f.stem for f in w.glob("*.tla")]; seen = set()
    while todo:
        m = todo.pop()
        if m in seen or m in STD: continue
        seen.add(m)
        if not (w / f"{m}.tla").exists():
            f = near(m, d, index)
            if f is None: lost[m] = 1; continue
            shutil.copy(f, w)
        todo += uses(undo.text(w, m))
    return set(lost)

def constants(w, m, seen=None):
    seen = set() if seen is None else seen; t = undo.text(w, m)
    if m in seen or t is None: return set()
    seen.add(m); out = set()
    for x in undo.extends(t): out |= constants(w, x, seen)
    for k in re.finditer(r"^[ \t]*CONSTANTS?\b(.*?)(?=^[ \t]*(?:VARIABLES?|ASSUME|INSTANCE|LOCAL|THEOREM|\w+(?:\([^)\n]*\))?[ \t]*==)|^-{4}|^={4}|\Z)", t, re.S | re.M): out |= set(re.findall(r"\w+", k[1]))
    return out

norm = lambda x: re.sub(r"^mc_?", "", x.lower())

def root(d, w, cfg):
    """Modulo raiz de una configuracion, o None si no es unico. Los nombres se usan sin mostrarlos."""
    t = cfg.read_text(errors="replace"); s = undo.sections(t)
    need = [x for k in ("SPECIFICATION", "INIT", "NEXT", "INVARIANT", "PROPERTY", "SYMMETRY", "VIEW", "CONSTRAINT", "CONSTRAINTS", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS") for x in s.get(k, [])]
    cons = set(re.findall(r"^\s*(?:CONSTANTS?\s+)?(\w+)\s*=", undo.strip(t), re.M))
    local = [f.stem for f in sorted(d.glob("*.tla"))]
    # el modulo con el mismo nombre tiene prioridad. Si a la configuracion le falta algo, la corrida base lo mostrara
    if cfg.stem in local and need and undo.definition(w, cfg.stem, need[0]): return cfg.stem
    ok = [m for m in local if all(undo.definition(w, m, x) for x in need)]
    if len(ok) > 1:
        fit = [m for m in ok if cons <= constants(w, m)]; ok = fit or ok
    pre = sorted((m for m in ok if norm(m) and norm(cfg.stem).startswith(norm(m))), key=lambda m: -len(norm(m)))
    if pre and (len(pre) == 1 or len(norm(pre[0])) > len(norm(pre[1]))): return pre[0]
    used = {u for m in local for u in uses(undo.text(d, m))}
    top = [m for m in ok if m not in used]
    return top[0] if len(top) == 1 else None

def main(corpus, clones, out):
    out.mkdir(parents=True); rows, notes, views = [], [], {}; tmp = Path(tempfile.mkdtemp())
    for p in csv.DictReader(open(corpus, encoding="utf-8-sig")):
        repo = p["repositorio"]; base = clones / repo.replace("/", "__")
        index = collections.defaultdict(list)
        for f in sorted(base.rglob("*.tla")):
            if ".toolbox" not in str(f): index[f.stem].append(f)
        why = collections.Counter(); specs = collections.defaultdict(list)
        for c in sorted(base.rglob("*.cfg")):
            rel = str(c.relative_to(base))
            if ".toolbox/" in rel or not re.search(r"^\s*(SPECIFICATION|INIT)\b", undo.strip(c.read_text(errors="replace")), re.M): continue
            if not rel.startswith(ONLY.get(repo, "")): why["fuera de la parte incluida"] += 1; continue
            if OLD.search(rel): why["carpeta antigua"] += 1; continue
            if TRACE.search(rel): why["valida trazas"] += 1; continue
            d = c.parent
            while not list(d.glob("*.tla")) and d != base: d = d.parent     # configuraciones en una subcarpeta
            if d not in views: w = tmp / f"v{len(views)}"; views[d] = (w, view(d, w, index))
            m = root(d, views[d][0], c)
            if m is None: why["modulo raiz no identificable"] += 1; continue
            r = d / f"{m}.tla"
            specs[str(r.relative_to(base))].append(rel)
        rnd = random.Random(f"{SEED}:{repo}"); keys = sorted(specs); rnd.shuffle(keys)
        for k in keys[:MAX_SPEC]:
            r = base / k; w = out / repo.replace("/", "__") / k.replace("/", "__")[:-4]
            for f in r.parent.glob("*.cfg"): w.mkdir(parents=True, exist_ok=True); shutil.copy(f, w)
            view(r.parent, w, index); miss = set(); todo, seen = [r.stem], set()
            while todo:
                m = todo.pop()
                if m in seen or m in STD: continue
                seen.add(m); t = undo.text(w, m)
                if t is None: miss.add(m)
                else: todo += uses(t)
            cf = sorted(specs[k]); rnd.shuffle(cf)
            for i, c in enumerate(cf[:MAX_CFG], 1):
                t = w / Path(c).name
                if not t.exists(): shutil.copy(base / c, t)
                rows.append(dict(id=f"B{len(rows)+1:04d}", project=repo, spec=k, orden=i, cfg=c, tla_run=str((w / r.name).relative_to(out)), cfg_run=str(t.relative_to(out)), modulos_faltantes=" ".join(sorted(miss))))
        notes.append(dict(repositorio=repo, especificaciones=len(specs), elegidas=min(len(specs), MAX_SPEC), configuraciones=sum(map(len, specs.values())), candidatas=sum(min(len(specs[k]), MAX_CFG) for k in keys[:MAX_SPEC]), omitidas="; ".join(f"{a} {b}" for a, b in sorted(why.items()))))
    for n, R in (("lista.csv", rows), ("resumen.csv", notes)):
        with open(out / n, "w", newline="") as h: w = csv.DictWriter(h, list(R[0]), lineterminator="\n"); w.writeheader(); w.writerows(R)

if __name__ == "__main__": main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))

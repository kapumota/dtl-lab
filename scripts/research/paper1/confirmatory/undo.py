"""Instrumento del estudio confirmatorio. Deshace el ultimo paso y mide si las propiedades declaradas lo detectan.

uso: undo.py LISTA.csv CLASSPATH SALIDA SEGUNDOS MEMORIA_MB PROCESOS
LISTA.csv lleva las columnas id,project,spec,tla,cfg con rutas absolutas.
"""
import csv, hashlib, json, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
KW = r"CONSTANTS?|INIT|NEXT|SPECIFICATION|INVARIANTS?|PROPERT(?:Y|IES)|SYMMETRY|VIEW|CONSTRAINTS?|ACTION_CONSTRAINTS?|CHECK_DEADLOCK|ALIAS|POSTCONDITION"
NL = {"INVARIANTS": "INVARIANT", "PROPERTIES": "PROPERTY"}
BOX = r"\[\]\s*\[(.*?)\]_\s*(<<.*?>>|\w+|\([^()]*\))"
END = r"(?=^[ \t]*(?:LOCAL[ \t]+)?\w+(?:\([^)\n]*\))?[ \t]*==|^[ \t]*(?:THEOREM|LEMMA|COROLLARY|ASSUME|VARIABLES?|CONSTANTS?)\b|^INSTANCE\b|^-{4,}|^={4,}|\Z)"

def strip(t):
    # conserva las columnas, porque TLA+ depende de la alineacion
    t = re.sub(r"\(\*.*?\*\)", lambda m: re.sub(r"[^\n]", " ", m[0]), t, flags=re.S)
    return re.sub(r"\\\*[^\n]*", "", t)

def text(d, mod):
    f = d / f"{mod}.tla"
    return strip(f.read_text(errors="replace")) if f.exists() else None

def extends(t):
    e = re.search(r"EXTENDS\s+(\w+(?:\s*,\s*\w+)*)", t)
    return re.findall(r"\w+", e[1]) if e else []

def definition(d, mod, name, seen=None):
    """Devuelve (texto alineado, modulo) o None."""
    seen = set() if seen is None else seen
    t = text(d, mod)
    if mod in seen or t is None: return None
    seen.add(mod)
    m = re.search(rf"^[ \t]*(?:LOCAL[ \t]+)?{re.escape(name)}(?:\([^)\n]*\))?[ \t]*==(.*?){END}", t, re.S | re.M)
    if m: return (" " * (m.start(1) - t.rfind("\n", 0, m.start(1)) - 1) + m[1]).rstrip(), mod
    # INSTANCE sin nombre tambien trae definiciones
    for x in extends(t) + re.findall(r"^[ \t]*INSTANCE\s+(\w+)", t, re.M):
        r = definition(d, x, name, seen)
        if r: return r
    return None

def variables(d, mod, seen=None):
    seen = set() if seen is None else seen
    t = text(d, mod)
    if mod in seen or t is None: return []
    seen.add(mod); out = []
    for x in extends(t): out += variables(d, x, seen)
    for m in re.finditer(r"^[ \t]*VARIABLES?\b\s*(\w+(?:\s*,\s*\w+)*)", t, re.M): out += re.findall(r"\w+", m[1])
    return list(dict.fromkeys(out))

def sections(cfg):
    p = re.split(rf"\b({KW})\b", strip(cfg)); d = {}
    for k, v in zip(p[1::2], p[2::2]): d.setdefault(NL.get(k, k), []).extend(v.split())
    return d

def without(cfg, drop):
    p = re.split(rf"\b({KW})\b", strip(cfg)); out = p[0]
    for k, v in zip(p[1::2], p[2::2]):
        if NL.get(k, k) not in drop: out += k + v
    return out

# ---- clasificacion automatica, con las mismas reglas y el mismo orden que la guia humana
def expand(d, mod, e, depth=0, seen=frozenset()):
    """Sustituye nombres por sus definiciones cuando aportan operadores temporales."""
    if depth > 6: return e
    def sub(m):
        cur, chain = mod, m[0].split("!"); r = None
        for i, n in enumerate(chain):
            r = definition(d, cur, n)
            if r is None: return m[0]
            q = re.match(r"\s*INSTANCE\s+(\w+)", r[0])
            if i < len(chain) - 1:
                if not q: return m[0]
                cur = q[1]
            elif q: return m[0]
        if (cur, chain[-1]) in seen: return m[0]
        x = expand(d, cur, r[0], depth + 1, seen | {(cur, chain[-1])})
        return "(" + x + ")" if re.search(r"\[\]|<>|~>|WF_|SF_", x) else m[0]
    return re.sub(r'(?<![\w"!])[A-Za-z_]\w*(?:!\w+)*(?![\w"])', sub, e)

def unwrap(e):
    while e.startswith("(") and e.endswith(")"):
        n = 0
        for i, ch in enumerate(e):
            n += (ch == "(") - (ch == ")")
            if n == 0 and i < len(e) - 1: return e
        e = e[1:-1].strip()
    return e

def conjuncts(e):
    """Conjunciones de nivel superior. Entra por parentesis y cuantificadores universales."""
    e = unwrap(e.strip())
    q = re.match(r"\\A\s+[^:]*?:(?!:)", e, re.S)
    if q: return conjuncts(e[q.end():])
    if e.startswith("/\\"): e = e[2:].strip(); e = unwrap(e)
    parts, n, last, i = [], 0, 0, 0
    while i < len(e):
        if e[i] in "([{": n += 1
        elif e[i] in ")]}": n -= 1
        elif e.startswith("<<", i): n += 1; i += 1
        elif e.startswith(">>", i): n -= 1; i += 1
        elif n == 0 and (e.startswith("=>", i) or e.startswith("~>", i) or e.startswith("\\/", i)): return [e]
        elif n == 0 and e.startswith("/\\", i): parts.append(e[last:i]); last = i + 2; i += 1
        i += 1
    parts = [x for x in parts + [e[last:]] if x.strip()]
    return [e] if len(parts) == 1 else [y for x in parts for y in conjuncts(x)]

def part(e):
    act = re.search(r"\[\]\s*\[(?!\])", e)
    if re.search(r"<>|~>|WF_|SF_", e): return "V"
    if act: return "T"
    if re.search(r"\[\].*=>\s*\(?\s*\[\]", e, re.S) : return "T"
    return "E" if "[]" in e else "I"     # I: predicado de estado inicial

def property_profile(d, mod, name):
    """Conserva la clase validada y registra los componentes para C2.

    La deteccion de accion no depende de la prioridad de part(): una formula
    con vivacidad y una accion en la misma subformula tambien se excluye.
    Es un clasificador sintactico, no una prueba semantica general.
    """
    r = definition(d, mod, name)
    if r is None:
        return dict(label="O", live=False, action=False, refinement=False, known=False)
    expanded = expand(d, r[1], r[0])
    k = [part(x) for x in conjuncts(re.sub(r"[ \t\n]+", " ", expanded))]
    types = set(k) - {"I"}
    refinement = "I" in k and "T" in k
    label = "R" if refinement else "O" if not types else "M" if len(types) > 1 else next(iter(types))
    action = ("T" in k or bool(re.search(r"\[\]\s*\[(?!\])|\[\].*=>\s*\(?\s*\[\]", expanded, re.S)))
    return dict(label=label, live="V" in k, action=action, refinement=refinement, known=label != "O")


def classify(d, mod, name):
    return property_profile(d, mod, name)["label"]


def c2_eligibility(profiles):
    if any(p["action"] or p["refinement"] for p in profiles): return "no"
    if any(not p["known"] for p in profiles): return "desconocido"
    return "si" if any(p["live"] for p in profiles) else "no"

# ---- antecedentes de implicaciones en invariantes (C3)
def top(e, op):
    n = i = 0
    while i < len(e):
        if e.startswith("<<", i): n += 1; i += 1
        elif e.startswith(">>", i): n -= 1; i += 1
        elif e[i] in "([{": n += 1
        elif e[i] in ")]}": n -= 1
        elif n == 0 and e.startswith(op, i) and not (op == "=>" and e[i - 1:i] == "<"): return i
        i += 1
    return -1

def blocks(e):
    """Separa una lista alineada de conjunciones. e conserva columnas."""
    L = [l for l in e.split("\n") if l.strip()]
    if not L or not L[0].lstrip().startswith("/\\"): return [e]
    c = len(L[0]) - len(L[0].lstrip()); out = []
    for l in L:
        if l[c:c + 2] == "/\\" and not l[:c].strip(): out.append([l[:c] + "  " + l[c + 2:]])
        elif not l[:c + 1].strip(): out[-1].append(l)
        else: return [e]
    return ["\n".join(x) for x in out]

def antecedents(e, path=()):
    """Antecedentes de implicaciones, tambien las anidadas en un consecuente. path acumula cuantificadores y condiciones previas."""
    out = []
    for b in blocks(e):
        s = b.strip()
        if s.startswith("(") and unwrap(s) != s:
            k = b.index("("); j = b.rindex(")"); out += antecedents(b[:k] + " " + b[k + 1:j], path); continue
        m = re.match(r"\s*\\A\s+([^:]*?):(?!:)", b, re.S)
        if m:
            out += antecedents(re.sub(r"[^\n]", " ", b[:m.end()]) + b[m.end():], path + (("q", m[1].strip()),)); continue
        if re.match(r"\s*(LET|IF|CASE)\b|\s*\\E", b): continue
        i = top(b, "=>")
        # una lista de disyunciones o un cuantificador sin parentesis contienen la implicacion, no son su antecedente
        if i > 0 and top(b[:i], "<=>") < 0 and not s.startswith("\\/") and top(b[:i], "\\A") < 0 and top(b[:i], "\\E") < 0 and "::" not in b[:i]:
            p = path + (("a", b[:i].rstrip()),); out.append(p)
            out += antecedents(re.sub(r"[^\n]", " ", b[:i + 2]) + b[i + 2:], p)
    return out

def witness(p):
    t = ""; n = 0
    for k, v in p:
        if k == "q": t += f"(\\E {v} :\n"; n += 1
        else: t += f"(\n{v}\n) /\\ "
    return t + "TRUE" + ")" * n

def antecedent_inventory(d, mod, invs):
    """Identidad estable dentro de la especificacion: modulo, invariante y ruta exacta.

    Se conserva el texto sin truncarlo, incluidos cuantificadores y condiciones
    previas. No se equiparan formulas por parecido textual.
    """
    result = []
    for iv in dict.fromkeys(invs):
        r = definition(d, mod, iv)
        if r is None:
            continue
        for ordinal, q in enumerate(antecedents(r[0])):
            identity = [r[1], iv, ordinal, q]
            key = hashlib.sha256(json.dumps(identity, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
            result.append(dict(id=key, module=r[1], invariant=iv, ordinal=ordinal,
                               path=q, status="desconocido", reason="sin_comprobar"))
    return result


def antecedent_verdict(rc, output):
    # El unico invariante de esta prueba es UWit. No basta un codigo de salida.
    if ((rc == 12 and re.search(r"Error: Invariant UWit is violated(?:\.|\s|$)", output))
            or (rc == 151 and re.search(r"Error: The invariant of UWit is equal to FALSE(?:\s|$)", output))):
        return "alcanzado"
    if rc == 0:
        return "no_alcanzado"
    return "desconocido"


# ---- TLC
def tlc(w, mod, extra=(), limit=None):
    cmd = ["java", f"-Xmx{MEM}m", "-cp", JARS, "tlc2.TLC", "-workers", "1", "-metadir", str(w / "st" / mod), "-config", mod + ".cfg", *extra, mod + ".tla"]
    try:
        p = subprocess.run(cmd, cwd=w, capture_output=True, text=True, timeout=limit or LIMIT, errors="replace"); rc, o = p.returncode, p.stdout + p.stderr
        if "OutOfMemoryError" in o or "No space left" in o: rc = -1
    except subprocess.TimeoutExpired as e:
        b = e.stdout or ""; o = (b.decode(errors="replace") if isinstance(b, bytes) else b) + "\nLIMITE AGOTADO"; rc = -1
    (w / f"{mod}.log").write_text(o); shutil.rmtree(w / "st" / mod, ignore_errors=True)
    n = re.findall(r"([\d,]+) distinct states found", o)
    return rc, int(n[-1].replace(",", "")) if n else "", o

def verdict(rc, o):
    """detecta, no_detecta, desconocido o error. Solo cuenta la violacion de una propiedad declarada."""
    if rc == -1 or "OutOfMemoryError" in o: return "desconocido"
    if re.search(r"Error: Invariant .* is violated", o): return "error_invariante"
    if rc in (12, 13) and re.search(r"(Action property|Temporal propert(?:y|ies)) .*(?:was|were|is) violated|Temporal properties were violated", o): return "detecta"
    return "no_detecta" if rc == 0 else f"error_rc{rc}"

FIELDS = "id project spec module config invariants properties classes status search base once many equivalent undo_occurs base_states once_states violated_once violated_many antecedents unreached unreached_text note c2_eligible c3_inventory c3_details".split()

def job(x):
    row = dict.fromkeys(FIELDS, ""); row.update({k: x[k] for k in ("id", "project", "spec")})
    try: return inner(x, row)
    except Exception as e: row["status"] = "error_instrumento"; row["note"] = repr(e)[:160]; return row

def inner(x, row):
    tla, cfgp = Path(x["tla"]), Path(x["cfg"]); d, mod = tla.parent, tla.stem
    cfg = cfgp.read_text(errors="replace"); s = sections(cfg); props, invs = s.get("PROPERTY", []), s.get("INVARIANT", [])
    profiles = [property_profile(d, mod, p) for p in props]
    cls = [p["label"] for p in profiles]
    ants = antecedent_inventory(d, mod, invs)
    # Si no se pudo resolver una invariante, no se presume inventario completo.
    inventory_complete = all(definition(d, mod, iv) is not None for iv in invs)
    row.update(c2_eligible=c2_eligibility(profiles),
               c3_inventory="completo" if inventory_complete else "incompleto",
               c3_details=json.dumps(ants, ensure_ascii=False))
    row.update(module=mod, config=cfgp.name, invariants=len(invs), properties=" ".join(props), classes=" ".join(cls), status="ok")
    w = OUT / x["id"]; shutil.copytree(d, w, ignore=shutil.ignore_patterns("*.pdf", "*.png", "*.toolbox", "states", ".git"))
    if cfgp.parent != d: shutil.copy(cfgp, w)
    if not (w / "TLAPS.tla").exists(): shutil.copy(Path(__file__).parent / "TLAPS.tla", w)
    def put(name, body, conf, ext=mod): (w / f"{name}.tla").write_text(f"---- MODULE {name} ----\nEXTENDS {ext}\n{body}\n====\n"); (w / f"{name}.cfg").write_text(conf)
    put("UBase", "", cfg); rc, n, o = tlc(w, "UBase"); row["base"], row["base_states"] = rc, n
    if rc == 11:    # el proyecto corre TLC con -deadlock. Un bloqueo nunca cuenta como deteccion
        cfg = without(cfg, {"CHECK_DEADLOCK"}) + "\nCHECK_DEADLOCK FALSE\n"; put("UBase", "", cfg); rc, n, o = tlc(w, "UBase")
        row["base"], row["base_states"], row["note"] = rc, n, "sin comprobar bloqueos. "
    if rc not in (0, -1): row["status"] = "base_falla"; return row
    # Busqueda parcial. El modelo original no mostro errores hasta agotar el limite. Solo se aceptan despues
    # los veredictos que no dependen de haber recorrido todos los estados
    full = rc == 0; row["search"] = "completa" if full else "parcial"
    if not full and "Computing initial states" not in o and "Finished computing initial states" not in o: row["status"] = "base_limite"; return row
    # C3, sobre el modelo original. Exige busqueda completa y reparte un solo limite entre todos los antecedentes
    hit = 0; miss = []; bad = 0; end = time.time() + LIMIT
    for i, ant in enumerate(ants):
        if not full:
            ant["reason"] = "base_parcial"; continue
        q = ant["path"]; name = f"UAnt{i}"; a = " y ".join(v for k, v in q if k == "a")
        put(name, f"UWit ==\n  ~{witness(q) if q[0][0] == 'q' else '(' + witness(q) + ')'}", without(cfg, {"INVARIANT", "PROPERTY", "POSTCONDITION", "ALIAS"}) + "\nINVARIANT UWit\n")
        left = end - time.time()
        if left < 1:
            ant["reason"] = "presupuesto_agotado"; bad += 1; continue
        rc, _, o = tlc(w, name, limit=left)
        ant.update(status=antecedent_verdict(rc, o), reason=f"tlc_rc_{rc}", log=name + ".log")
        if ant["status"] == "alcanzado": hit += 1
        elif ant["status"] == "no_alcanzado": miss.append(ant["invariant"] + ": " + re.sub(r"\s+", " ", a).strip())
        else: bad += 1
    if full: row.update(antecedents=hit + len(miss), unreached=len(miss), unreached_text=" | ".join(miss)[:400])
    row["c3_details"] = json.dumps(ants, ensure_ascii=False)
    if bad: row["note"] += f"{bad} antecedentes no evaluables"
    # modelo modificado
    vs = variables(d, mod); outer = ""
    if not vs: row["status"] = "forma_no_soportada"; row["note"] = "sin variables"; return row
    U = "<<" + ", ".join(vs) + ">>"
    if s.get("SPECIFICATION"):
        r = definition(d, mod, s["SPECIFICATION"][0]); t = r[0] if r else ""
        if not re.search(BOX, t, re.S):
            for y in dict.fromkeys(re.findall(r"\b[A-Za-z_]\w*\b", t)):
                z = definition(d, mod, y)
                if z and re.search(BOX, z[0], re.S): outer, t = re.sub(rf"\b{y}\b", "UInner", t), z[0]; break
        m = re.search(BOX, t, re.S)
        if not m or len(re.findall(BOX, t, re.S)) != 1: row["status"] = "forma_no_soportada"; return row
        N = " " * (m.start(1) - t.rfind("\n", 0, m.start(1)) - 1) + m[1]
        hole = lambda b: t[:m.start()] + b + t[m.end():]
    elif s.get("INIT") and s.get("NEXT"):
        N = "  " + s["NEXT"][0]; hole = lambda b: f"  {s['INIT'][0]} /\\ {b}"
    else: row["status"] = "forma_no_soportada"; return row
    def model(once):
        same = "uused \\/ " if once else ""
        restore = " /\\ ".join(f"{v}' = uprev[{i}]" for i, v in enumerate(vs, 1))
        return (f"VARIABLES uprev, uused\nuall == {U}\nUNext ==\n{N}\n"
                f"UStep ==\n  /\\ UNext\n  /\\ uprev' = IF {same}uall' = uall THEN uprev ELSE uall\n  /\\ UNCHANGED uused\n"
                f"UUndo ==\n  /\\ {'~uused' if once else 'TRUE'}\n  /\\ uprev # uall\n  /\\ {restore}\n"
                # despues del unico retroceso no hace falta recordar nada, y asi no se multiplican estados
                + ("  /\\ uused' = TRUE\n  /\\ uprev' = <<>>\n" if once else "  /\\ UNCHANGED <<uprev, uused>>\n")
                + "UInner ==\n" + hole(f"(uprev = uall /\\ uused = FALSE /\\ [][UStep \\/ UUndo]_<<{', '.join(vs)}, uprev, uused>>)")
                + f"\nUSpec ==\n{outer or '  UInner'}\nUNever == ~uused\nUAllowed == [][UUndo => UNext]_<<{', '.join(vs)}, uprev, uused>>")
    live = any(c not in "ET" for c in cls)
    drop = {"SPECIFICATION", "INIT", "NEXT", "VIEW", "POSTCONDITION", "ALIAS"} | ({"SYMMETRY"} if live else set())
    keep = without(cfg, drop) + "\nSPECIFICATION USpec\n"; bare = without(cfg, drop | {"INVARIANT", "PROPERTY"}) + "\nSPECIFICATION USpec\n"
    put("UCtl", model(True), bare + "INVARIANT UNever\n"); rc, _, o = tlc(w, "UCtl"); row["undo_occurs"] = {12: "si", 0: "no", -1: "desconocido"}.get(rc, f"error_rc{rc}")
    if row["undo_occurs"] != "si": row["status"] = "no_se_deshace" if rc == 0 else "error_modificado"; row["note"] += " ".join(re.findall(r"Error: (.*)", o)[:2])[:150]; return row
    put("UEq", model(True), bare + "PROPERTY UAllowed\n"); rc, _, o = tlc(w, "UEq"); row["equivalent"] = "si" if rc == 0 else "no" if rc in (12, 13) and "violated" in o else "desconocido"
    if not props:       # sin propiedades temporales no hay nada que pueda detectarlo. Vale tambien con busqueda parcial
        row["once"] = row["many"] = "no_detecta"; return row
    for k, once in (("once", True), ("many", False)):
        nm = "UOnce" if once else "UMany"; put(nm, model(once), keep); rc, n, o = tlc(w, nm); row[k] = verdict(rc, o)
        # con busqueda parcial, una violacion solo se atribuye al retroceso si el contraejemplo lo contiene
        if not full and once and row[k] == "detecta" and "uused = TRUE" not in o: row[k] = "desconocido"
        if not full and not once and row[k] == "detecta": row[k] = "desconocido"
        if once: row["once_states"] = n
        row["violated_" + k] = " ".join(re.findall(r"Error: (.*(?:violated).*)", o)[:1])[:150]
    if any(str(row[k]).startswith("error") for k in ("once", "many")): row["status"] = "error_modificado"
    return row

if __name__ == "__main__":
    LIST, JARS, OUT, LIMIT, MEM, JOBS = sys.argv[1], sys.argv[2], Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
    OUT.mkdir(parents=True); rows = list(csv.DictReader(open(LIST)))
    with open(OUT / "resultados.csv", "w", newline="") as h, ThreadPoolExecutor(JOBS) as e:
        c = csv.DictWriter(h, FIELDS, lineterminator="\n"); c.writeheader()
        for r in e.map(job, rows): c.writerow(r); h.flush()
    print("FIN")

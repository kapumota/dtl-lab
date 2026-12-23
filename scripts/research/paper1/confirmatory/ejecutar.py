"""Ejecuta el estudio. Por especificacion prueba configuraciones en el orden sorteado hasta reunir tres utilizables.

uso: ejecutar.py SELECCION CLASSPATH SALIDA [SEGUNDOS=600] [MEMORIA_MB=8192] [PROCESOS=1] [HORAS=72]
Alterna entre proyectos, para que un corte por tiempo no deje fuera a ninguno. Pasadas HORAS desde el primer inicio
no empieza configuraciones nuevas y las anota como no_ejecutada. Se puede interrumpir y reanudar. Cada especificacion terminada queda en SALIDA/partes.
"""
import csv, hashlib, itertools, json, platform, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import undo
USE = 3

def usable(r): return r["status"] == "ok"

def spec(item):
    key, rows = item; part = undo.OUT / "partes" / (hashlib.sha256("|".join(key).encode()).hexdigest()[:16] + ".json")
    if part.exists(): return json.loads(part.read_text())
    done = []
    for x in sorted(rows, key=lambda r: int(r["orden"])):
        if sum(map(usable, done)) == USE: break
        if time.time() > END:
            done.append({**dict.fromkeys(undo.FIELDS, ""), "id": x["id"], "project": x["project"], "spec": x["spec"], "status": "no_ejecutada", "orden": x["orden"]}); continue
        w = undo.OUT / x["id"]
        if w.exists(): undo.shutil.rmtree(w)      # resto de una interrupcion
        r = undo.job(dict(id=x["id"], project=x["project"], spec=x["spec"], tla=SEL / x["tla_run"], cfg=SEL / x["cfg_run"])); r["orden"] = x["orden"]; done.append(r)
    part.write_text(json.dumps(done, ensure_ascii=False))
    print(time.strftime("%d/%m %H:%M"), len(list(part.parent.glob("*.json"))), "de", TOTAL, "especificaciones terminadas", flush=True); return done

if __name__ == "__main__":
    SEL = Path(sys.argv[1]).resolve(); a = sys.argv[4:] + ["600", "8192", "1", "72"][len(sys.argv[4:]):]
    undo.JARS, undo.OUT, undo.LIMIT, undo.MEM = sys.argv[2], Path(sys.argv[3]).resolve(), int(a[0]), int(a[1]); (undo.OUT / "partes").mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(SEL / "lista.csv"))); G = [(k, list(v)) for k, v in itertools.groupby(rows, key=lambda r: (r["project"], r["spec"]))]
    turn = {}; pos = {}      # primera especificacion de cada proyecto, luego la segunda, y asi
    for k, _ in G: pos[k] = turn[k[0]] = turn.get(k[0], -1) + 1
    G.sort(key=lambda g: pos[g[0]]); TOTAL = len(G)
    t0 = undo.OUT / "inicio.txt"
    if not t0.exists(): t0.write_text(str(time.time()))
    END = float(t0.read_text()) + float(a[3]) * 3600
    env = dict(horas=float(a[3]), sistema=platform.platform(), java=subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.split("\n")[0], segundos=undo.LIMIT, memoria_mb=undo.MEM, procesos=int(a[2]),
               jars={Path(j).name: hashlib.sha256(Path(j).read_bytes()).hexdigest() for j in undo.JARS.split(":")}, lista=hashlib.sha256((SEL / "lista.csv").read_bytes()).hexdigest())
    (undo.OUT / "entorno.json").write_text(json.dumps(env, indent=1))
    with ThreadPoolExecutor(int(a[2])) as e: R = [r for p in e.map(spec, G) for r in p]
    with open(undo.OUT / "resultados.csv", "w", newline="") as h: w = csv.DictWriter(h, undo.FIELDS + ["orden"], lineterminator="\n"); w.writeheader(); w.writerows(R)
    print("FIN", len(G), "especificaciones", len(R), "configuraciones")

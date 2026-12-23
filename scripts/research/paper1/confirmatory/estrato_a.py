"""Lista del estrato A. uso: estrato_a.py CLON_DE_tlaplus_Examples piloto_usadas.csv SALIDA"""
import collections, csv, glob, json, shutil, sys
from pathlib import Path
EX, used, out = Path(sys.argv[1]), {r["cfg"] for r in csv.DictReader(open(sys.argv[2]))}, Path(sys.argv[3]); out.mkdir(parents=True); rows = []; n = collections.Counter()
for f in sorted(glob.glob(str(EX / "specifications/*/manifest.json"))):
    for m in json.load(open(f))["modules"]:
        for c in m["models"]:
            if c["mode"] != "exhaustive search" or c["result"] != "success" or c["path"] in used: continue
            s = m["path"]; w = out / "ejemplos" / s.replace("/", "__")[:-4]; n[s] += 1
            if not w.exists():
                w.mkdir(parents=True)
                for x in (EX / s).parent.iterdir():
                    if x.suffix in (".tla", ".cfg"): shutil.copy(x, w)
            if not (w / Path(c["path"]).name).exists(): shutil.copy(EX / c["path"], w)
            rows.append(dict(id=f"A{len(rows)+1:04d}", project="tlaplus/Examples", spec=s, orden=n[s], cfg=c["path"], tla_run=str((w / Path(s).name).relative_to(out)), cfg_run=str((w / Path(c["path"]).name).relative_to(out)), modulos_faltantes=""))
with open(out / "lista.csv", "w", newline="") as h: w = csv.DictWriter(h, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), "configuraciones", len(n), "especificaciones")

"""Comprueba el instrumento contra los casos de respuesta conocida. uso: check_known_answers.py CLASSPATH"""
import csv, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent
# caso: (una vez, sin limite, equivalente, antecedentes, no alcanzados)
E = {"T01": "detecta detecta no 0 0", "T02": "no_detecta no_detecta no 0 0", "T03": "no_detecta no_detecta si 0 0", "T04": "no_detecta detecta no 0 0",
     "T05": "detecta detecta no 0 0", "T06": "detecta detecta no 0 0", "T07": "detecta detecta no 0 0", "T08": "no_detecta no_detecta no 2 1",
     "T09": "detecta detecta no 0 0", "T10": "detecta detecta no 0 0", "T11": "no_detecta no_detecta no 0 0", "T12": "no_detecta detecta no 0 0",
     "T13": "no_detecta no_detecta no 3 1", "T14": "no_detecta no_detecta no 0 0"}
P = {"P01": "parcial no_detecta no", "P02": "parcial detecta no", "P03": "parcial desconocido no"}     # modelos que no caben en el limite

def run(pattern, limit):
    with tempfile.TemporaryDirectory() as t:
        L = Path(t) / "l.csv"
        with open(L, "w") as h:
            h.write("id,project,spec,tla,cfg\n")
            for f in sorted((H / "known_answer").glob(pattern)): h.write(f"{f.stem},known,{f.stem[:3]},{f},{f.with_suffix('.cfg')}\n")
        subprocess.run([sys.executable, "-I", str(H / "undo.py"), str(L), sys.argv[1], f"{t}/o", limit, "1500", "2"], check=True, stdout=subprocess.DEVNULL)
        return list(csv.DictReader(open(f"{t}/o/resultados.csv")))

bad = 0
for rows, want, keys in ((run("T*.tla", "120"), E, ("once", "many", "equivalent", "antecedents", "unreached")), (run("P*.tla", "8"), P, ("search", "once", "equivalent"))):
    bad += len(rows) != len(want)
    for r in rows:
        got = " ".join(r[k] for k in keys); ok = got == want[r["spec"]]; bad += not ok
        print("OK   " if ok else "FALLA", r["id"], got)
sys.exit(bool(bad))

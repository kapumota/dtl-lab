"""Acuerdo entre la clasificacion del autor y la del programa. uso: comparar.py ronda.csv clases_programa.csv (columnas Id y Clase)"""
import csv, random, sys
L = lambda f: {r["Id"]: r["Clase"].strip()[:1] for r in csv.DictReader(open(f, encoding="utf-8-sig")) if r["Clase"].strip()}
a, b = L(sys.argv[1]), L(sys.argv[2]); ids = sorted(set(a) & set(b)); print("Pares", len(ids), "sin respuesta", len(set(b) - set(a)))
def kappa(P):
    n = len(P); o = sum(x == y for x, y in P) / n; e = sum((sum(x == c for x, _ in P) / n) * (sum(y == c for _, y in P) / n) for c in set(sum(P, ()))); return 1.0 if e == 1 else (o - e) / (1 - e)
P = [(a[i], b[i]) for i in ids]; rnd = random.Random(20261216); m = sorted(kappa(rnd.choices(P, k=len(P))) for _ in range(5000))
print(f"Acuerdo {sum(x == y for x, y in P) / len(P):.1%}. Kappa {kappa(P):.2f} [{m[125]:.2f}, {m[4874]:.2f}]"); print("Desacuerdos", " ".join(f"{i}:{a[i]}/{b[i]}" for i in ids if a[i] != b[i]))

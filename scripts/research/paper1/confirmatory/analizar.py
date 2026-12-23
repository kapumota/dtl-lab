"""Analisis fijado en el protocolo. uso: analizar.py resultados.csv > informe.txt"""
import collections, csv, json, math, random, sys
SEED, B = 20261216, 10000
C = collections.Counter

def wilson(k, n, z=1.959964):
    if not n: return (float("nan"),) * 2
    p = k / n; c = p + z * z / 2 / n; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n); return (c - h) / (1 + z * z / n), (c + h) / (1 + z * z / n)

def boot(groups):
    """Promedio entre grupos, con intervalo percentil remuestreando grupos."""
    v = [sum(g) / len(g) for g in groups]
    if not v: return float("nan"), float("nan"), float("nan")
    rnd = random.Random(SEED); m = sorted(sum(rnd.choices(v, k=len(v))) / len(v) for _ in range(B)); return sum(v) / len(v), m[int(.025 * B)], m[int(.975 * B) - 1]

def c3_states(rows):
    """Un mismo antecedente debe estar no alcanzado en TODAS las filas intentadas.

    Filas sin inventario, parciales, no ejecutadas o con antecedente ausente
    no constituyen evidencia de no alcanzabilidad. Se conserva lo inconcluso.
    """
    groups = collections.defaultdict(list)
    for r in rows:
        if "c3_details" not in r or "c3_inventory" not in r:
            raise ValueError("CSV anterior a C3 corregido: no se puede reconstruir identidad")
        details = json.loads(r["c3_details"]) if r["c3_details"] else []
        values = {a["id"]: a["status"] for a in details}
        if len(values) != len(details) or not set(values.values()) <= {"alcanzado", "no_alcanzado", "desconocido"}:
            raise ValueError("Registro C3 invalido")
        groups[r["project"], r["spec"]].append((values, r["c3_inventory"] == "completo"))
    result = {}
    for key, configs in groups.items():
        ids = set().union(*(set(v) for v, _ in configs))
        complete = all(c for _, c in configs)
        if not ids:
            result[key] = ("sin_antecedentes" if complete else "sin_inventario", False)
            continue
        states = [[v.get(i, "desconocido") for v, _ in configs] for i in sorted(ids)]
        any_miss = any("no_alcanzado" in v for v in states)
        if all(c for _, c in configs) and any(all(s == "no_alcanzado" for s in v) for v in states):
            state = "si"
        elif complete and all("alcanzado" in v for v in states):
            state = "no"
        else:
            state = "desconocido"
        result[key] = state, any_miss
    return result


def c2_rows(rows):
    if any(r.get("c2_eligible") not in ("si", "no", "desconocido") for r in rows):
        raise ValueError("CSV anterior a C2 corregido o clasificacion invalida")
    return [r for r in rows if r["c2_eligible"] == "si"]


def main(R):
    pc = lambda t: "{:.1%} [{:.1%}, {:.1%}]".format(*t)
    print("Configuraciones", len(R)); [print("  ", k, v) for k, v in C(r["status"] for r in R).most_common()]
    ok = [r for r in R if r["status"] == "ok"]; eq = [r for r in ok if r["equivalent"] == "si"]; ok = [r for r in ok if r["equivalent"] != "si"]
    print("Mutantes equivalentes, fuera del denominador", len(eq)); print("Equivalencia desconocida, dentro del denominador", sum(r["equivalent"] == "desconocido" for r in ok))
    print("Busqueda", dict(C(r.get("search") or "completa" for r in ok)))
    S, F = collections.defaultdict(list), collections.defaultdict(list)
    for r in ok:
        S[r["project"], r["spec"]].append(r["once"])
        if r.get("search") != "parcial": F[r["project"], r["spec"]].append(r["once"])
    def state(v): return "detecta" if "detecta" in v else "desconocido" if "desconocido" in v else "no_detecta"
    S = {k: state(v) for k, v in S.items()}; F = {k: state(v) for k, v in F.items()}; print("Especificaciones utilizables", len(S), dict(C(S.values())))

    def c1(name, unknown, key=lambda p: p, S=S):
        G = collections.defaultdict(list)
        for (p, _), v in S.items():
            if v == "desconocido" and unknown is None: continue
            G[key(p)].append(v == "no_detecta" or (v == "desconocido" and unknown))
        t = boot(list(G.values())); print(f"{name}. grupos {len(G)}. sin deteccion {pc(t)}"); return len(G), t
    print("\nC1. Deshacer un paso una vez")
    n, t = c1("Principal, sin los desconocidos", None)
    _, low = c1("Desconocidos contados como deteccion, el caso mas desfavorable", False); c1("Desconocidos contados como no deteccion", True); c1("Agrupado por autor", None, lambda p: p.split("/")[0]); c1("Solo configuraciones con busqueda completa", None, S=F)
    V = collections.defaultdict(list)
    for (p, _), v in S.items():
        if v != "desconocido": V[p].append(v == "no_detecta")
    k = sum(sum(v) * 2 > len(v) for v in V.values()); print(f"Un voto por proyecto, mayoria estricta sin deteccion {k} de {len(V)}. Wilson [{wilson(k, len(V))[0]:.1%}, {wilson(k, len(V))[1]:.1%}]")
    for p in sorted(V): print(f"   {p}  {sum(V[p])} de {len(V[p])} sin deteccion")
    print("Decision.", "No concluyente, menos de 12 proyectos" if n < 12 else "El patron se repite" if t[1] > 1 / 3 and low[1] > 1 / 3 else "No concluyente, depende de los resultados desconocidos" if t[1] > 1 / 3 else "No se confirma")
    print("\nC2. Configuraciones con vivacidad, sin accion ni refinamiento")
    L = c2_rows(ok)
    print("Elegibilidad C2", dict(C(r["c2_eligible"] for r in ok)))
    a = [r for r in L if r["many"] == "detecta" and r["once"] in ("detecta", "no_detecta")]; b = sum(r["once"] == "no_detecta" for r in a)
    print(f"Con vivacidad {len(L)}. Detectan sin limite {len(a)}. Se pierden con un solo retroceso {b}" + (f" ({b / len(a):.1%}, Wilson [{wilson(b, len(a))[0]:.1%}, {wilson(b, len(a))[1]:.1%}])" if a else ""))
    print("\nC3. Mismo antecedente nunca alcanzado")
    A = c3_states(R); counts = C(v[0] for v in A.values())
    k, no, unknown = (counts[x] for x in ("si", "no", "desconocido")); n = k + no + unknown
    print("Estados por especificacion", dict(counts))
    lo, hi = wilson(k, k + no)
    point = k / (k + no) if k + no else float("nan")
    print(f"Especificaciones con implicaciones identificadas {n}. Confirmadas {k}, refutadas {no}, inconclusas {unknown}. Proporcion entre concluyentes {point:.1%}, Wilson [{lo:.1%}, {hi:.1%}]. En al menos una configuracion {sum(v[1] for v in A.values())}")
    if n: print(f"Sensibilidad sobre implicaciones identificadas: [{k/n:.1%}, {(k+unknown)/n:.1%}]")
    for key, (state, _) in sorted(A.items()): print("C3", *key, state)


if __name__ == "__main__":
    with open(sys.argv[1], newline="") as stream:
        main(list(csv.DictReader(stream)))

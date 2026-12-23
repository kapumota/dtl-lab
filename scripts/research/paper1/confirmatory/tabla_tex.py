"""Tabla en LaTeX para el manuscrito. uso: tabla_tex.py resultados.csv > table-confirmatory.tex"""
import collections, csv, sys
R = [r for r in csv.DictReader(open(sys.argv[1]))]; S = collections.defaultdict(list); ALL = collections.defaultdict(set)
for r in R:
    ALL[r["project"]].add(r["spec"])
    if r["status"] == "ok" and r["equivalent"] != "si": S[r["project"], r["spec"]].append(r["once"])
st = lambda v: "d" if "detecta" in v else "u" if "desconocido" in v else "n"
print("\\begin{table}[htbp]\n\\centering\n\\footnotesize\n\\caption{Confirmatory study: one undone step, by project. Usable specifications are those with at least one usable configuration.}\n\\label{tab:confirmatory}\n\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\nProject & Selected & Usable & Detected & Not detected & Unknown \\\\\n\\midrule")
T = [0] * 5
for p in sorted(ALL, key=str.lower):
    v = [st(x) for (q, _), x in S.items() if q == p]; n = [len(ALL[p]), len(v), v.count("d"), v.count("n"), v.count("u")]; T = [a + b for a, b in zip(T, n)]
    print("\\texttt{" + p.replace("_", "\\_") + "} & " + " & ".join(map(str, n)) + " \\\\")
print("\\midrule\nTotal & " + " & ".join(map(str, T)) + " \\\\\n\\bottomrule\n\\end{tabular}\n\\end{table}")

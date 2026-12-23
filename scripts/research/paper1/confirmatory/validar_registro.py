"""Comprueba integridad de la ronda antes de cerrar el registro."""
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

CLASSES = set("RMVTEO")


def read_classes(path):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"Id", "Clase"} <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: faltan columnas Id y Clase")
        for row in reader:
            key = (row["Id"] or "").strip()
            value = (row["Clase"] or "").strip()
            match = re.fullmatch(r"([RMVTEO])(?:[ .:-].*)?", value)
            if not key or key in result or not match:
                raise ValueError(f"{path}: identificador repetido o clase inválida ({key!r})")
            result[key] = match[1]
    return result


def agreement(a, b):
    if not a or a.keys() != b.keys():
        raise ValueError("Las dos rondas deben tener los mismos identificadores")
    n = len(a)
    observed = sum(a[k] == b[k] for k in a) / n
    ca, cb = Counter(a.values()), Counter(b.values())
    expected = sum(ca[c] * cb[c] for c in CLASSES) / n**2
    if math.isclose(expected, 1):
        raise ValueError("Kappa indefinido para estas clasificaciones")
    return (observed - expected) / (1 - expected)


def compare_search(root, found):
    """Documenta los cambios de la búsqueda desde la consulta del protocolo. No cambia el corpus, que ya está fijado."""
    with (root / "corpus/corpus_88.csv").open(encoding="utf-8-sig", newline="") as stream:
        fixed = {r["repositorio"] for r in csv.DictReader(stream) if r["fuente"] in ("búsqueda", "ambas")}
    low = {name.lower() for name in found}
    gone = sorted(n for n in fixed if n.lower() not in low)
    new = sorted(n for n in found if n.lower() not in {f.lower() for f in fixed})
    if len(gone) > len(fixed) / 2:
        raise ValueError("La respuesta no corresponde a la búsqueda del protocolo. Revise la dirección usada")
    lines = [f"Consulta del protocolo {len(fixed)} repositorios. Respuesta guardada {len(found)}.",
             "El corpus se fijó con la consulta del protocolo y no cambia por estas diferencias.",
             "Ya no aparecen: " + (", ".join(gone) or "ninguno"), "Aparecen ahora: " + (", ".join(new) or "ninguno")]
    (root / "corpus/diferencias_busqueda.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    root = Path(__file__).resolve().parent
    expected = {
        "items.json": "87229a9633e2e6f33af1506926a6dbab2f15a13effefd2d6b997feeb210b671c",
        "clave_NO_COMPARTIR.json": "fddf01a88d13cbae7728403a98c4b5500f43672784d71b411c6662d4f7e0398c",
        "clases_programa.csv": "49da7c3f112cd294b9e7f442ff69c1b05f363fad04b8acbca6d399b1355c73e1",
    }
    for name, digest in expected.items():
        if hashlib.sha256((root / "clasificacion" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"La huella de {name} difiere del protocolo v5")
    a = read_classes(root / "clasificacion/ronda_autor.csv")
    b = read_classes(root / "clasificacion/clases_programa.csv")
    if len(a) != 78:
        raise ValueError(f"Se esperaban 78 propiedades y hay {len(a)}")
    kappa = agreement(a, b)
    if kappa < 0.61:
        raise ValueError(f"Kappa {kappa:.6f}, inferior a 0.61")
    search = json.loads((root / "corpus/respuesta_busqueda_github.json").read_text())
    if not isinstance(search.get("items"), list) or search.get("incomplete_results"):
        raise ValueError("Respuesta de búsqueda incompleta o inválida")
    if search.get("total_count") != len(search["items"]):
        raise ValueError(f"La respuesta trae {len(search['items'])} de {search.get('total_count')} repositorios. "
                         "Guárdela con per_page=100")
    compare_search(root, {item["full_name"] for item in search["items"]})
    print(f"Ronda válida: 78 propiedades, kappa {kappa:.6f}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        sys.exit(str(exc))

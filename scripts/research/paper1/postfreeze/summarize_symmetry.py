"""Resume corridas TLC completas sin atribuir resultados a corridas ausentes."""
import argparse
import hashlib
import json
import re
import statistics
from datetime import datetime
from pathlib import Path


def parse_run(directory):
    fields = dict(line.split("=", 1) for line in
                  (directory / "result.txt").read_text().splitlines() if "=" in line)
    log = (directory / "stdout.log").read_text()
    if fields.get("exit_code") != "0" or "Model checking completed. No error has been found." not in log:
        raise ValueError(f"Corrida incompleta o fallida: {directory}")
    states = re.search(r"([\d,]+) states generated, ([\d,]+) distinct states found, 0 states left on queue\.", log)
    depth = re.search(r"The depth of the complete state graph search is (\d+)\.", log)
    if not states or not depth:
        raise ValueError(f"Falta el cierre del grafo: {directory}")
    elapsed = (datetime.fromisoformat(fields["end_utc"].replace("Z", "+00:00")) -
               datetime.fromisoformat(fields["start_utc"].replace("Z", "+00:00"))).total_seconds()
    if elapsed < 0:
        raise ValueError(f"Tiempo negativo: {directory}")
    return dict(run=directory.name, seconds=elapsed,
                generated=int(states[1].replace(",", "")),
                distinct=int(states[2].replace(",", "")), depth=int(depth[1]),
                config_sha256=hashlib.sha256((directory / "profile.cfg").read_bytes()).hexdigest())


def collect(directory, expected):
    if expected < 1:
        raise ValueError("El número esperado debe ser positivo")
    metadata = dict(line.split("=", 1) for line in
                    (directory / "run-metadata.txt").read_text().splitlines() if "=" in line)
    if metadata.get("sha256") != "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88":
        raise ValueError("SHA de TLC inesperado")
    if metadata.get("repetitions") != str(expected):
        raise ValueError("El número registrado de repeticiones difiere del esperado")
    dirs = sorted(p for p in directory.iterdir() if p.is_dir() and re.fullmatch(r"rep\d+", p.name))
    if {p.name for p in dirs} != {f"rep{i:02d}" for i in range(1, expected + 1)}:
        raise ValueError("Faltan repeticiones o hay nombres inesperados")
    for d in dirs:
        hashes = {}
        for line in (d / "SHA256SUMS.txt").read_text().splitlines():
            digest, name = line.split(None, 1)
            hashes[name.strip()] = digest
        if set(hashes) != {"profile.cfg", "stdout.log", "stderr.log", "result.txt", "CrossShardCommitLargeSymmetry.tla", "CrossShardCommit.tla"}:
            raise ValueError(f"Manifiesto incompleto: {d}")
        for name, digest in hashes.items():
            if hashlib.sha256((d / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Huella incorrecta: {d / name}")
    for d in dirs:
        for filename, key in (("CrossShardCommitLargeSymmetry.tla", "model_sha256"),
                              ("CrossShardCommit.tla", "base_sha256")):
            if hashlib.sha256((d / filename).read_bytes()).hexdigest() != metadata.get(key):
                raise ValueError(f"Modelo distinto del registrado: {d / filename}")
    rows = [parse_run(p) for p in dirs]
    if any(r["config_sha256"] != metadata.get("config_sha256") for r in rows):
        raise ValueError("La configuración difiere de la registrada")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expected", type=int, default=10)
    args = parser.parse_args()
    try:
        rows = collect(args.directory, args.expected)
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(str(exc))
    result = {"runs": rows, "seconds_median": statistics.median(r["seconds"] for r in rows),
              "distinct_values": sorted({r["distinct"] for r in rows}),
              "depth_values": sorted({r["depth"] for r in rows})}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

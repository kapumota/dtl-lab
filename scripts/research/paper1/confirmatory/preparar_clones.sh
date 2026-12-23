#!/usr/bin/env bash
# Descarga solo los .tla y .cfg del corpus, en los commits fijados. uso: preparar_clones.sh corpus_16.csv CARPETA_NUEVA
set -euo pipefail
csv="$(realpath "$1")"; out="$(realpath -m "$2")"; [[ ! -e "$out" ]] || { echo "ERROR: ya existe $out" >&2; exit 2; }
mkdir -p "$out"
python3 -c "import csv,sys
for r in csv.DictReader(open(sys.argv[1])): print(r['repositorio'], r['commit'])" "$csv" | while read -r repo sha; do
  d="$out/${repo/\//__}"; git init -q "$d"; git -C "$d" remote add origin "https://github.com/$repo"
  git -C "$d" fetch -q --depth 1 --filter=blob:none origin "$sha" </dev/null
  git -C "$d" sparse-checkout set --no-cone '*.tla' '*.cfg'; git -C "$d" checkout -q "$sha" </dev/null
  [[ "$(git -C "$d" rev-parse HEAD)" == "$sha" ]] || { echo "ERROR: $repo" >&2; exit 1; }
  echo "$repo listo"
done

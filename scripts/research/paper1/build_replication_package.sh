#!/usr/bin/env bash
# Construye un paquete con solo lo necesario para repetir las comprobaciones del Paper 1.
# Uso: build_replication_package.sh SALIDA.zip. Toma los archivos del arbol de trabajo versionado.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
out="$(realpath -m "${1:?falta la ruta de salida}")"
[[ ! -e "$out" ]] || { echo "ERROR: ya existe $out" >&2; exit 2; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
pkg="$tmp/paper1-replication"; mkdir -p "$pkg" "$tmp/classes"
cd "$root"
tests=(src/test/java/dltlab/{sharding,trace,conformance,simulation})
# El compilador determina que clases necesita el paper. El resto de DLT-Lab queda fuera.
mapfile -t entry < <(find "${tests[@]}" -name '*.java'; echo src/main/java/dltlab/trace/TraceCatalogExporter.java; find src/main/java/dltlab/conformance -name '*.java')
javac -encoding UTF-8 -implicit:class -sourcepath src/main/java:src/test/java -d "$tmp/classes" -verbose "${entry[@]}" 2> "$tmp/verbose"
mapfile -t java < <(grep -oE 'src/(main|test)/java/[A-Za-z0-9_/]+\.java' "$tmp/verbose" | sort -u)
{
  printf '%s\n' "${java[@]}"
  git ls-files LICENCE CITATION.cff Makefile .gitignore .dockerignore experiments/paper1 specs/tla specs/alloy specs/trace \
    scripts/formal scripts/conformance scripts/export_trace_catalog.sh \
    scripts/research/paper1/g2_p3 scripts/research/paper1/postfreeze scripts/research/paper1/exploratory scripts/research/paper1/confirmatory \
    docs/research/paper1/evidencia-gates-2026-11-20/g2_p3/G2P3_TESTIGOS_JAVA.tsv \
    docs/research/paper1/AUDITORIA_2026-12-15.md .github/workflows/formal-verification.yml results/formal/README.md \
    docs/research/paper1/{CIERRE_CIENTIFICO_FASE_6,CIERRE_CONFORMIDAD_FASE_7,MODELO_MULTISESION_MUTANTES}.md
} | sort -u | while IFS= read -r f; do install -D -m "$(stat -c %a "$f")" "$f" "$pkg/$f"; done
cp scripts/research/paper1/replication/{README.md,run.sh} "$pkg/"
(cd "$pkg" && find . -type f ! -name SHA256SUMS.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
mkdir -p "$(dirname "$out")"; (cd "$tmp" && zip -qrX "$out" paper1-replication)
echo "Clases Java incluidas: ${#java[@]}. Paquete: $out"

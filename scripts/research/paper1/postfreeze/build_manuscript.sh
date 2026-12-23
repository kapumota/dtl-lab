#!/usr/bin/env bash
# Compila una copia aislada con la plantilla oficial de Springer Nature.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
out="$(realpath -m "${1:?Uso: build_manuscript.sh DIRECTORIO_NUEVO [draft|release]}")"
mode=${2:-draft}
[[ "$mode" == draft || "$mode" == release ]] || { echo "Modo inválido" >&2; exit 2; }
[[ ! -e "$out" ]] || { echo "La salida ya existe" >&2; exit 2; }
src="$root/manuscript/paper1/sqj"
if [[ "$mode" == release ]] && grep -R -n -i -E 'AUTHOR TO CONFIRM|\[RESULT:|to be checked|pending institutional' "$src" --include='*.tex' --include='*.bib'; then
  echo "Quedan declaraciones, resultados o notas internas sin completar" >&2
  exit 2
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
if [[ -n "${SN_TEMPLATE_ZIP:-}" ]]; then
  cp "$SN_TEMPLATE_ZIP" "$tmp/template.zip"
else
  curl -fL --retry 3 'https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12' -o "$tmp/template.zip"
fi
echo '812e76dcaa9c28dc1bff1fb6065d51729b67d4ea140552a05088317414a3ecae  '"$tmp/template.zip" | sha256sum -c --quiet
mkdir -p "$(dirname "$out")"
mkdir "$out" "$out/source"
cp -R "$src/." "$out/source/"
unzip -p "$tmp/template.zip" sn-article-template/sn-jnl.cls > "$out/source/sn-jnl.cls"
unzip -p "$tmp/template.zip" sn-article-template/bst/sn-basic.bst > "$out/source/sn-basic.bst"
cd "$out/source"
engine=${SN_TEX_ENGINE:-latexmk}
case "$engine" in
  latexmk) latexmk -pdf -interaction=nonstopmode -halt-on-error main-sn.tex > "$out/build.log" 2>&1 ;;
  tectonic) tectonic --keep-logs main-sn.tex > "$out/build.log" 2>&1 ;;
  *) echo "Motor inválido: use latexmk o tectonic" >&2; exit 2 ;;
esac
if grep -E 'There were undefined (references|citations)|Citation .* undefined|Reference .* undefined' main-sn.log; then
  echo "Hay referencias sin resolver" >&2; exit 1
fi
cp main-sn.pdf "$out/manuscript.pdf"
{
  printf 'engine=%s\nmode=%s\ntemplate_sha256=%s\n' "$engine" "$mode" '812e76dcaa9c28dc1bff1fb6065d51729b67d4ea140552a05088317414a3ecae'
  pdfinfo "$out/manuscript.pdf" | grep '^Pages:'
  sha256sum "$out/manuscript.pdf"
} > "$out/build-info.txt"

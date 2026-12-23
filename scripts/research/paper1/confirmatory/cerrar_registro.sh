#!/usr/bin/env bash
# Construye un archivo público después de la ronda ciega. No publica nada.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
root="$PWD"
for f in corpus/respuesta_busqueda_github.json clasificacion/ronda_autor.csv clasificacion/clases_programa.csv clasificacion/clave_NO_COMPARTIR.json clasificacion/items.json; do
  [[ -s "$f" ]] || { echo "Falta $f" >&2; exit 2; }
done
# Primero muestra el acuerdo y los desacuerdos, para que se puedan revisar aunque el cierre se detenga.
PYTHONDONTWRITEBYTECODE=1 python3 programa/comparar.py clasificacion/ronda_autor.csv clasificacion/clases_programa.csv | tee clasificacion/acuerdo.txt
PYTHONDONTWRITEBYTECODE=1 python3 validar_registro.py
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
tar --exclude='./clasificacion/clave_NO_COMPARTIR.json' --exclude='./PENDIENTES_ANTES_DE_PUBLICAR.md' \
  --exclude='./REGISTRO_DOI.txt' --exclude='./SHA256SUMS.txt' --exclude='__pycache__' -cf - . | tar -C "$stage" -xf -
(cd "$stage" && find . -type f ! -path './SHA256SUMS.txt' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
out="$(realpath -m "$root/../Registro_Zenodo_$(date -u +%Y%m%d_%H%M%S).zip")"
[[ ! -e "$out" ]] || { echo "La salida ya existe" >&2; exit 2; }
(cd "$stage" && zip -qr "$out" .)
echo "Archivo público preparado en $out"

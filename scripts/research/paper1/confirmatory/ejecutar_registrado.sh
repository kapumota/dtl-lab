#!/usr/bin/env bash
# Valida el entorno de la ejecución registrada antes de continuar.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="$(realpath -m "${1:?uso: ejecutar_registrado.sh CARPETA [PROCESOS]}")"
procs="${2:-1}"
[[ "$procs" =~ ^[1-9][0-9]*$ ]] || { echo "Número de procesos inválido" >&2; exit 2; }
[[ -f "$here/REGISTRO_DOI.txt" ]] || { echo "Falta REGISTRO_DOI.txt" >&2; exit 2; }
doi="$(tr -d '\r\n' < "$here/REGISTRO_DOI.txt")"
[[ "$doi" =~ ^10\.5281/zenodo\.[0-9]+$ ]] || { echo "Indique el DOI real de Zenodo" >&2; exit 2; }
grep -q 'clasificacion/ronda_autor.csv' "$here/SHA256SUMS.txt" || { echo "Este no es el paquete registrado. Descargue de Zenodo el ZIP que creó cerrar_registro.sh y ejecute desde ahí" >&2; exit 2; }
(cd "$here" && sha256sum -c --quiet SHA256SUMS.txt)
(cd "$here/herramientas" && sha256sum -c --quiet SHA256SUMS.txt)
java -version 2>&1 | grep -Eq 'version "17[.]' || { echo "Se requiere JDK 17" >&2; exit 2; }
mkdir -p "$work"
export PAPER1_RUN_CONTROL="$work/control_ejecucion.txt"
{
  printf 'doi=%s\nprocesos=%s\n' "$doi" "$procs"
  printf 'registro_sha256='; sha256sum "$here/SHA256SUMS.txt" | cut -d' ' -f1
  java -version 2>&1
} > "$work/control_actual.tmp"
if [[ -f "$PAPER1_RUN_CONTROL" ]]; then
  cmp -s "$work/control_actual.tmp" "$PAPER1_RUN_CONTROL" || { rm "$work/control_actual.tmp"; echo "El entorno difiere del inicio de la ejecución" >&2; exit 2; }
  rm "$work/control_actual.tmp"
else
  [[ ! -e "$work/listo" && ! -e "$work/salida" ]] || { rm "$work/control_actual.tmp"; echo "Salida previa sin control de ejecución" >&2; exit 2; }
  mv "$work/control_actual.tmp" "$PAPER1_RUN_CONTROL"
fi
exec bash "$here/correr_todo.sh" "$work" "$procs"

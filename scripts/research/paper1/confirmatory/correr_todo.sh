#!/usr/bin/env bash
# Corre el estudio completo, despues del registro en Zenodo. uso: correr_todo.sh CARPETA_DE_TRABAJO [PROCESOS]
# Si se interrumpe, repita la misma orden y continua donde quedo.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; work="$(realpath -m "${1:?falta la carpeta de trabajo}")"; procs="${2:-1}"
die() { echo "ERROR: $*" >&2; exit 1; }
[[ -s "$here/REGISTRO_DOI.txt" ]] || die "falta REGISTRO_DOI.txt. Publique primero el registro y guarde ahi su DOI"
for c in java git python3 sha256sum zip; do command -v "$c" >/dev/null || die "falta $c"; done
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || die "se necesita Python 3.11 o posterior"
v="$(java -version 2>&1 | head -1 | grep -oE '[0-9]+' | head -1)"; [[ "$v" -ge 17 ]] || die "se necesita Java 17"
mem="$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)"; (( mem >= 9 * procs )) || die "hay $mem GiB libres y se necesitan $((9 * procs))"
mkdir -p "$work"; disk="$(df -BG --output=avail "$work" | tail -1 | tr -dc 0-9)"; (( disk >= 50 )) || die "hay $disk GB libres en disco y se piden 50"
cd "$here"; sha256sum -c --quiet SHA256SUMS.txt || die "algun archivo del paquete cambio despues del registro"
export PYTHONDONTWRITEBYTECODE=1
CP="$here/herramientas/tla2tools.jar:$here/herramientas/CommunityModules-deps.jar"
if [[ ! -e "$work/listo" ]]; then
  echo "== 1 de 4. Casos de respuesta conocida"; python3 programa/check_known_answers.py "$CP"
  echo "== 2 de 4. Descarga y seleccion"; t="$(mktemp -d "$work/prep.XXXX")"
  bash programa/preparar_clones.sh corpus/corpus_16.csv "$t/clones"
  python3 programa/seleccionar.py corpus/corpus_16.csv "$t/clones" "$t/seleccion"
  cmp "$t/seleccion/lista.csv" seleccion/lista.csv; (cd "$t/seleccion" && sha256sum -c --quiet "$here/seleccion/archivos.sha256")
  echo "$t/seleccion" > "$work/listo"
fi
echo "== 3 de 4. Ejecucion, como maximo unas 72 horas"
python3 programa/ejecutar.py "$(cat "$work/listo")" "$CP" "$work/salida" 600 8192 "$procs" 72
echo "== 4 de 4. Analisis"; python3 programa/analizar.py "$work/salida/resultados.csv" | tee "$work/salida/informe.txt"
out="$work/Resultados_para_revisar_$(date +%Y%m%d_%H%M).zip"; cp REGISTRO_DOI.txt "$work/salida/"
(cd "$work/salida" && zip -qr "$out" resultados.csv informe.txt entorno.json inicio.txt REGISTRO_DOI.txt partes $(find . -name 'U*.log'))
echo "TERMINADO. Envie este archivo: $out"

#!/usr/bin/env bash
# Estrato A, ejemplos publicos. Se corre despues de correr_todo.sh, como maximo unas 12 horas. uso: correr_estrato_A.sh CARPETA_DE_TRABAJO [PROCESOS]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; work="$(realpath -m "${1:?falta la carpeta de trabajo}")/estrato_A"; procs="${2:-1}"; export PYTHONDONTWRITEBYTECODE=1
[[ -s REGISTRO_DOI.txt ]] || { echo "ERROR: falta REGISTRO_DOI.txt" >&2; exit 1; }
CP="$PWD/herramientas/tla2tools.jar:$PWD/herramientas/CommunityModules-deps.jar"; c=59fd4c8af32d7e4d6787a5547a8955a0e0aa893e
if [[ ! -e "$work/listo" ]]; then
  mkdir -p "$work"; t="$(mktemp -d "$work/prep.XXXX")"; git init -q "$t/ex"; git -C "$t/ex" fetch -q --depth 1 https://github.com/tlaplus/Examples "$c"; git -C "$t/ex" checkout -q "$c"
  python3 programa/estrato_a.py "$t/ex" seleccion/piloto_usadas.csv "$t/sel"; cmp "$t/sel/lista.csv" seleccion/lista_estrato_A.csv; echo "$t/sel" > "$work/listo"
fi
python3 programa/ejecutar.py "$(cat "$work/listo")" "$CP" "$work/salida" 600 8192 "$procs" 12
python3 programa/analizar.py "$work/salida/resultados.csv" | tee "$work/salida/informe.txt"
echo "TERMINADO. Envie la carpeta $work/salida"

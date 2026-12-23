#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 2 || $# -gt 4 ]]; then
  echo "Uso: $0 JAR DIRECTORIO_NUEVO [CONFIG] [REPETICIONES]" >&2
  exit 64
fi
jar_path=$(realpath "$1")
out=$(realpath -m "$2")
config=$(realpath "${3:-$(dirname "$0")/large_symmetry.cfg}")
model=$(realpath "$(dirname "$0")/../CrossShardCommitLargeSymmetry.tla")
reps=${4:-10}
[[ "$reps" =~ ^[1-9][0-9]*$ ]] || { echo "Repeticiones inválidas" >&2; exit 64; }
expected=936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88
actual=$(sha256sum "$jar_path" | awk '{print $1}')
[[ "$actual" == "$expected" ]] || { echo "SHA-256 de TLC incorrecto" >&2; exit 65; }
[[ ! -e "$out" ]] || { echo "La salida ya existe: $out" >&2; exit 2; }
mkdir -p "$(dirname "$out")"
mkdir "$out"
java -version >"$out/java-version.txt" 2>&1
{
  printf 'jar=%s\nsha256=%s\nworkers=2\ntimeout_seconds=1800\nrepetitions=%s\n' "$jar_path" "$actual" "$reps"
  printf 'config_sha256=%s\n' "$(sha256sum "$config" | cut -d' ' -f1)"
  printf 'model_sha256=%s\n' "$(sha256sum "$model" | cut -d' ' -f1)"
  printf 'base_sha256=%s\n' "$(sha256sum "$(dirname "$model")/CrossShardCommit.tla" | cut -d' ' -f1)"
} >"$out/run-metadata.txt"
status=0
for ((rep=1; rep<=reps; rep++)); do
  repdir="$out/rep$(printf '%02d' "$rep")"
  mkdir "$repdir"
  cp "$config" "$repdir/profile.cfg"
  cp "$model" "$repdir/CrossShardCommitLargeSymmetry.tla"
  cp "$(dirname "$model")/CrossShardCommit.tla" "$repdir/CrossShardCommit.tla"
  start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  set +e
  (cd "$repdir" && timeout --signal=TERM --kill-after=10s 1800s java -cp "$jar_path" tlc2.TLC \
    -workers 2 -metadir states -config profile.cfg CrossShardCommitLargeSymmetry.tla) \
    >"$repdir/stdout.log" 2>"$repdir/stderr.log"
  rc=$?
  set -e
  end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  printf 'start_utc=%s\nend_utc=%s\nexit_code=%s\n' "$start" "$end" "$rc" >"$repdir/result.txt"
  (cd "$repdir" && sha256sum profile.cfg stdout.log stderr.log result.txt CrossShardCommitLargeSymmetry.tla CrossShardCommit.tla > SHA256SUMS.txt)
  if [[ $rc -ne 0 ]]; then status=1; fi
done
exit "$status"

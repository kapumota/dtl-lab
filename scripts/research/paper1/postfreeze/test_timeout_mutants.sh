#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../../../../" && pwd)
out=${1:-"$root/results/paper1-timeout-mutants"}
mkdir -p "$out"
manager="$root/src/main/java/dltlab/sharding/ShardManager.java"
protocol="$root/src/main/java/dltlab/sharding/protocol/AtomicCommitProtocol.java"
run_variant() {
  local name=$1 file=$2 old=$3 new=$4 scope=${5:-}
  local d="$out/$name"; rm -rf "$d"; mkdir -p "$d/src/main/java" "$d/src/test/java" "$d/classes"
  cp -R "$root/src/main/java/." "$d/src/main/java/"
  cp "$root/src/test/java/dltlab/sharding/TimeoutExpirationTest.java" "$d/src/test/java/"
  python3 - "$d/src/main/java/$file" "$old" "$new" "$scope" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8"); old, new, scope = sys.argv[2:5]
# El ancla puede repetirse en otros metodos. El ambito fija el metodo que se quiere mutar.
start = s.index(scope) if scope else 0
at = s.find(old, start)
if at < 0: raise SystemExit(f"mutation anchor not found: {p}")
if not scope and s.count(old) != 1: raise SystemExit(f"ambiguous mutation anchor: {p}")
p.write_text(s[:at] + new + s[at+len(old):], encoding="utf-8")
PY
  javac --release 17 -encoding UTF-8 -d "$d/classes" $(find "$d/src/main/java" -name '*.java') "$d/src/test/java/TimeoutExpirationTest.java" >"$d/compile.stdout" 2>"$d/compile.stderr"
  set +e
  java -cp "$d/classes" dltlab.sharding.TimeoutExpirationTest >"$d/test.stdout" 2>"$d/test.stderr"
  local rc=$?
  set -e
  printf '%s\n' "$rc" >"$d/exit_code.txt"
  if [[ $rc -eq 0 ]]; then echo "SURVIVED $name"; return 1; fi
  if [[ $rc -ne 1 ]] || ! grep -q 'java.lang.AssertionError:' "$d/test.stderr"; then
    echo "ERROR $name: fallo de ejecución ajeno a la aserción (exit $rc)" >&2
    return 1
  fi
  echo "KILLED $name (assertion, test exit $rc)"
}
run_variant no-expiration-call dltlab/sharding/ShardManager.java '            expireTimedOutSessions();' '            // mutation: expiration omitted'
run_variant expires-at-deadline dltlab/sharding/ShardManager.java 'currentRound > session.timeoutRound()' 'currentRound >= session.timeoutRound()'
run_variant skips-source-unlock dltlab/sharding/protocol/AtomicCommitProtocol.java '            source.unlockUtxo(session.transfer().sourceUtxo().key());' '            // mutation: source unlock omitted' 'public synchronized AbortResult timeout('
run_variant skips-terminal-status dltlab/sharding/protocol/AtomicCommitProtocol.java '            session.markTimedOut("La transferencia vencio antes de ser confirmada por el shard destino.",' '            if (false) session.markTimedOut("La transferencia vencio antes de ser confirmada por el shard destino.",' 'public synchronized AbortResult timeout('

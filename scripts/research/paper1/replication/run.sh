#!/usr/bin/env bash
# Repeats the checks behind the paper that need no archived data. New output directory required.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
out="$(realpath -m "${1:?usage: run.sh NEW_OUTPUT_DIR}")"; [[ ! -e "$out" ]] || { echo "ERROR: $out exists" >&2; exit 2; }
mkdir -p "$out"; pf=scripts/research/paper1/postfreeze
tlc="${TLC_JAR:-$PWD/.formal-tools/tla/1.7.4/tla2tools.jar}"
alloy="${ALLOY_JAR:-$PWD/.formal-tools/alloy/6.2.0/org.alloytools.alloy.dist-6.2.0.jar}"
step() { echo "== $1"; shift; "$@" > "$out/$name.log" 2>&1 || { tail -20 "$out/$name.log"; echo "FAILED: $name" >&2; exit 1; }; }
java_tests() {
  mkdir -p "$out/classes"
  javac -encoding UTF-8 -d "$out/classes" $(find src -name '*.java')
  for t in $(grep -rl 'static void main' src/test/java | sed 's#src/test/java/##;s#\.java$##;s#/#.#g' | grep -vE 'V2WitnessExportTest|V2DecisionWitnessTest' | sort); do
    echo "-- $t"; java -cp "$out/classes" "$t"
  done
  mkdir -p "$out/witness"
  java -cp "$out/classes" dltlab.conformance.v2.V2WitnessExportTest "$out/witness"
  java -cp "$out/classes" dltlab.conformance.v2.V2DecisionWitnessTest "$out/witness"
  cmp "$out/witness/G2P3_TESTIGOS_JAVA.tsv" docs/research/paper1/evidencia-gates-2026-11-20/g2_p3/G2P3_TESTIGOS_JAVA.tsv
}
name=01-java;         step "Java tests and recorded histories" java_tests
name=02-models;       step "Valid models and ten mutants (RQ1, RQ2)" bash scripts/formal/run_formal_research.sh
# The usual wrapper records a git commit, which a package does not have. The two replays are called directly.
traces() { bash scripts/conformance/run_trace_replay.sh "$out/trace-valid" && bash scripts/conformance/run_negative_trace_corpus.sh "$out/trace-negative"; }
name=03-traces;       step "Trace replay (RQ3)" traces
name=04-witnesses;    step "TLC witnesses" python3 $pf/witnesses/run_witnesses.py --spec-dir specs/tla --jar "$tlc" --out "$out/tlc-witness.csv"
name=05-alloy;        step "Alloy witnesses" python3 $pf/witnesses/run_alloy_witnesses.py --als specs/alloy/CrossShardCommit.als --jar "$alloy" --out "$out/alloy-witness.csv"
name=06-matrix;       step "Mutant-by-property matrix" python3 $pf/mutant_matrix.py "$out/mutant-matrix" --jar "$tlc"
name=07-rollback;     step "Rollback extension of V2.2" python3 $pf/compensation.py "$out/compensation" --jar "$tlc"
echo "ALL CHECKS PASSED. Logs in $out"

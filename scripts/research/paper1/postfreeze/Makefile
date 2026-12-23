# Post-freeze supplement. No historical output is overwritten.
PYTHON ?= python3
REPO_ROOT ?= $(abspath ../../../..)
MODEL_ROOT ?= $(REPO_ROOT)/specs
TLC_JAR ?= $(REPO_ROOT)/.formal-tools/tla/1.7.4/tla2tools.jar
ALLOY_JAR ?= $(REPO_ROOT)/.formal-tools/alloy/6.2.0/org.alloytools.alloy.dist-6.2.0.jar
RUN_OUT ?= verification-output/run-author-approved

.PHONY: check-static check-witness-tools check-jdk17 check-generated-antecedents paper1-all paper1-v11-plan paper1-v11-run paper1-compensation
check-static:
	$(PYTHON) -m compileall -q witnesses tests
	TLC_JAR="$(TLC_JAR)" $(PYTHON) -m unittest discover -s tests -v
check-generated-antecedents:
	$(PYTHON) witnesses/generate_antecedent_witnesses.py --model "$(MODEL_ROOT)/tla/CrossShardCommit.tla" --out witnesses/GeneratedAntecedentWitness.tla --manifest evidence/generated-antecedents.csv --check
check-witness-tools:
	@test -r "$(TLC_JAR)" || (echo "ERROR: falta JAR TLC fijado: $(TLC_JAR)"; exit 2)
	@test -r "$(ALLOY_JAR)" || (echo "ERROR: falta JAR Alloy fijado: $(ALLOY_JAR)"; exit 2)
	@test -r "$(MODEL_ROOT)/tla/CrossShardCommit.tla" || (echo "ERROR: falta modelo TLA+"; exit 2)
	@test -r "$(MODEL_ROOT)/alloy/CrossShardCommit.als" || (echo "ERROR: falta modelo Alloy"; exit 2)
	@test -r "$(MODEL_ROOT)/tla/research/paper1_v2_2/matrix.csv" || (echo "ERROR: falta matriz V2.2"; exit 2)
	@test -r "$(REPO_ROOT)/Makefile" || (echo "ERROR: falta repositorio completo"; exit 2)
check-jdk17:
	@java -version 2>&1 | grep -E 'version "17[.]' >/dev/null || (echo "ERROR: ejecutar con JDK 17"; exit 2)

# Un solo comando: runners, fuentes, V2.2 y Java original. No es la campaña V1 de 1.272 tareas.
# RUN_OUT debe ser nuevo para que ninguna ejecución borre otra.
paper1-all:
	@test -x "$${DLT_TIME_COMMAND:-/usr/bin/time}" || (echo "ERROR: se requiere GNU time; indique DLT_TIME_COMMAND" >&2; exit 2)
	@test ! -e "$(RUN_OUT)" || (echo "ERROR: ya existe RUN_OUT=$(RUN_OUT)"; exit 2)
	@mkdir -p "$(dir $(RUN_OUT))"
	@mkdir "$(RUN_OUT)"
	$(PYTHON) environment.py "$(TLC_JAR)" "$(ALLOY_JAR)" > "$(RUN_OUT)/environment.json"
	$(MAKE) check-static check-generated-antecedents check-witness-tools check-jdk17 TLC_JAR="$(TLC_JAR)"
	$(PYTHON) witnesses/run_witnesses.py --spec-dir "$(MODEL_ROOT)/tla" --jar "$(TLC_JAR)" --out "$(RUN_OUT)/tlc-witness.csv" --keep-logs "$(RUN_OUT)/tlc-logs"
	$(PYTHON) witnesses/run_alloy_witnesses.py --als "$(MODEL_ROOT)/alloy/CrossShardCommit.als" --jar "$(ALLOY_JAR)" --out "$(RUN_OUT)/alloy-witness.csv" --keep-logs "$(RUN_OUT)/alloy-logs"
	$(PYTHON) witnesses/run_v22_reconstruction.py --v22-dir "$(MODEL_ROOT)/tla/research/paper1_v2_2" --jar "$(TLC_JAR)" --out "$(RUN_OUT)/v22-reconstruction.csv" --keep-logs "$(RUN_OUT)/v22-logs"
	$(PYTHON) pilots.py generated "$(RUN_OUT)/generated" --jar "$(TLC_JAR)"
	$(PYTHON) pilots.py v11 "$(RUN_OUT)/v11" --jar "$(TLC_JAR)"
	$(PYTHON) pilots.py g2 "$(RUN_OUT)/g2" --jar "$(TLC_JAR)"
	$(PYTHON) compensation.py "$(RUN_OUT)/compensation" --jar "$(TLC_JAR)"
	$(PYTHON) mutant_matrix.py "$(RUN_OUT)/mutant-matrix" --jar "$(TLC_JAR)"
	bash test_timeout_mutants.sh "$(abspath $(RUN_OUT))/timeout-mutants"
	bash validate_isolated.sh "$(REPO_ROOT)" > "$(RUN_OUT)/java-validate.log" 2>&1
	@cd "$(RUN_OUT)" && find . -type f ! -name 'RUN_SHA256SUMS.txt' -print0 | sort -z | xargs -0 sha256sum > RUN_SHA256SUMS.txt
	@echo "POST-FREEZE checks complete. RUN_OUT=$(RUN_OUT). No historical results modified."

paper1-compensation:
	$(PYTHON) compensation.py "$(RUN_OUT)" --jar "$(TLC_JAR)"

paper1-v11-plan:
	$(PYTHON) pilots.py v11 "$(RUN_OUT)"
paper1-v11-run:
	$(PYTHON) pilots.py v11 "$(RUN_OUT)" --jar "$(TLC_JAR)"

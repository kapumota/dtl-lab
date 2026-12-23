### Paper 1 replication package

This package contains only the part of DLT-Lab that supports the article. Teaching modules that the cross-shard protocol does not use are left out.

Requirements are Linux, JDK 17, Python 3.11 or later, and the pinned TLC 1.7.4 and Alloy 6.2.0 files.

```bash
sha256sum -c SHA256SUMS.txt
bash scripts/research/paper1/postfreeze/install_tools.sh
bash run.sh /tmp/paper1-check
```

| Article | Files |
|---|---|
| Table of families | `experiments/paper1/configurations.csv`, `experiments/paper1/cases.json` |
| V1 models and mutants | `specs/tla`, `specs/alloy` |
| V2.2 model | `specs/tla/research/paper1_v2_2` |
| Witnesses, mutant matrix, rollback extension | `scripts/research/paper1/postfreeze` |
| Large bounds with symmetry (about 25 minutes, not in `run.sh`) | `specs/tla/postfreeze/run_large_symmetry.sh` |
| Public specifications, exploratory (needs a clone of `tlaplus/Examples`) | `scripts/research/paper1/exploratory/reset_probe` |
| Undoing one step on the same specifications | `scripts/research/paper1/confirmatory` |
| Raw results of the 1,272 tasks and the Java mutation study | https://doi.org/10.5281/zenodo.24516596 |

`run.sh` repeats representative checks. It does not repeat the 1,272-task campaign or its cost measurements.

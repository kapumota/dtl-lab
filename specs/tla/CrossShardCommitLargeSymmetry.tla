---- MODULE CrossShardCommitLargeSymmetry ----
EXTENDS CrossShardCommit, TLC

\* Each symmetry group permutes one disjoint model-value sort. Keeping the
\* groups separate avoids mappings between shard, transfer, and validator IDs.
ShardSymmetry == Permutations(Shards)
TransferSymmetry == Permutations(Transfers)
ValidatorSymmetry == Permutations(Validators)

AllSymmetry == ShardSymmetry \cup TransferSymmetry \cup ValidatorSymmetry
====

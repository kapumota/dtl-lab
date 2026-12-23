---- MODULE GeneratedAntecedentWitness ----
EXTENDS CrossShardCommit
\* Generado de CrossShardCommit.tla; SHA-256: 600269ca5cad700796769cbeab272bfe38c2659ae1e228e04c43bf804ac1fdb5
\* Testigo: TLC halla contraejemplo a NotReach_* si el antecedente es alcanzable.
\* No inferir no-vacuidad de otros disyuntos; revisar cada obligación por separado.

Antecedent_DestinationCreditRequiresValidReceipt == \E t \in Transfers : (destinationCredit[t])
NotReach_DestinationCreditRequiresValidReceipt == ~Antecedent_DestinationCreditRequiresValidReceipt

Antecedent_DecisionConsistency == \E t \in Transfers : (status[t] = "Committed")
NotReach_DecisionConsistency == ~Antecedent_DecisionConsistency

Antecedent_EventuallyReleasedAfterTimeout == \E t \in Transfers : (status[t] = "Aborted")
NotReach_EventuallyReleasedAfterTimeout == ~Antecedent_EventuallyReleasedAfterTimeout

Antecedent_QuorumRequired == \E t \in Transfers : (status[t] = "Committed")
NotReach_QuorumRequired == ~Antecedent_QuorumRequired

====

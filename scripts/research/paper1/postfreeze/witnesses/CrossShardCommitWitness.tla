---- MODULE CrossShardCommitWitness ----
EXTENDS CrossShardCommit

(***************************************************************************)
(* Testigos de alcanzabilidad (no vacuidad) para las siete propiedades V1. *)
(*                                                                         *)
(* Tecnica. Cada NotReach_Wxx es la negacion del predicado de interes.     *)
(* Se verifica como INVARIANT. Si TLC reporta violacion, el contraejemplo  *)
(* es el testigo y el predicado es alcanzable. Si TLC termina sin error,   *)
(* el predicado es inalcanzable en ese perfil, y toda propiedad cuyo       *)
(* antecedente sea ese predicado se cumple de forma vacua.                 *)
(*                                                                         *)
(* Este modulo no modifica CrossShardCommit.tla. Solo lo extiende.         *)
(***************************************************************************)

\* P1 NoReceiptReplay. Un recibo fue consumido una vez.
W01_ReceiptConsumed ==
    \E t \in Transfers : receiptUseCount[t] = 1

\* P1 NoReceiptReplay. Tras el primer consumo sigue disponible otra copia
\* lista del recibo. La proteccion de replay es la unica guarda que lo bloquea.
W02_ReplayAttemptPending ==
    \E t \in Transfers, c \in 1..ReceiptCopies :
        /\ receiptUseCount[t] = 1
        /\ ReceiptMessage(t, c, FALSE) \in messages

\* P2 DestinationCreditRequiresValidReceipt. Hay credito en destino.
W03_DestinationCredited ==
    \E t \in Transfers : destinationCredit[t]

\* P3 DecisionConsistency. Existe una transferencia confirmada.
W04_Committed ==
    \E t \in Transfers : status[t] = "Committed"

\* P4 EventuallyReleasedAfterTimeout. Existe una transferencia abortada.
W05_Aborted ==
    \E t \in Transfers : status[t] = "Aborted"

\* P5 QuorumRequired. Confirmada con quorum alcanzado.
W06_CommittedWithQuorum ==
    \E t \in Transfers :
        /\ status[t] = "Committed"
        /\ Cardinality(votes[t]) >= Quorum

\* P5 QuorumRequired. Preparada, con credito, a un voto del quorum.
\* La guarda de quorum es lo unico que impide confirmar.
W07_QuorumBlocksCommit ==
    \E t \in Transfers :
        /\ Quorum >= 2
        /\ status[t] = "Prepared"
        /\ destinationCredit[t]
        /\ Cardinality(votes[t]) = Quorum - 1

\* P6 NoValueLossAtTermination. Rama confirmada con credito.
W08_CommittedWithCredit ==
    \E t \in Transfers :
        /\ status[t] = "Committed"
        /\ destinationCredit[t]

\* P6 NoValueLossAtTermination. Rama abortada con liberacion de fondos.
W09_AbortedWithRelease ==
    \E t \in Transfers :
        /\ status[t] = "Aborted"
        /\ fundsReleased[t]

\* P7 TerminalStateIrreversibility. Decision terminal Committed registrada.
W10_TerminalCommitted ==
    \E t \in Transfers : terminalStatus[t] = "Committed"

\* P7 TerminalStateIrreversibility. Decision terminal Aborted registrada.
W11_TerminalAborted ==
    \E t \in Transfers : terminalStatus[t] = "Aborted"

\* Concurrencia. Una transferencia ya decidio mientras otra sigue bloqueada.
W12_InterleavedSessions ==
    \E t1, t2 \in Transfers :
        /\ t1 # t2
        /\ terminalStatus[t1] # "None"
        /\ status[t2] = "Locked"

\* Mensajes retrasados. Una copia retrasada fue liberada y queda lista.
W13_DelayedReceiptReleased ==
    \E t \in Transfers, c \in DelayedCopies :
        ReceiptMessage(t, c, FALSE) \in messages

NotReach_W01 == ~W01_ReceiptConsumed
NotReach_W02 == ~W02_ReplayAttemptPending
NotReach_W03 == ~W03_DestinationCredited
NotReach_W04 == ~W04_Committed
NotReach_W05 == ~W05_Aborted
NotReach_W06 == ~W06_CommittedWithQuorum
NotReach_W07 == ~W07_QuorumBlocksCommit
NotReach_W08 == ~W08_CommittedWithCredit
NotReach_W09 == ~W09_AbortedWithRelease
NotReach_W10 == ~W10_TerminalCommitted
NotReach_W11 == ~W11_TerminalAborted
NotReach_W12 == ~W12_InterleavedSessions
NotReach_W13 == ~W13_DelayedReceiptReleased

====

### Especificaciones TLA+ del commit cross-shard

#### Modelos

| Modelo | Archivo | Uso |
|---|---|---|
| V1 | `CrossShardCommit.tla` | Campaña congelada de 1272 tareas. Un estado global por transferencia |
| V1 con simetría | `CrossShardCommitLargeSymmetry.tla` | Perfil large posterior a la campaña, en `postfreeze/` |
| V2.2 | `research/paper1_v2_2/CrossShardCommitV2.tla` | Estado separado de origen, destino y decisión. Archivos congelados con hash |

#### Variables de V1

`status`, `terminalStatus`, `sourceShard`, `targetShard`, `locked`, `receiptOwner`, `receiptUseCount`, `destinationCredit`, `fundsReleased`, `messages` y `votes`.

#### Propiedades de V1

`NoReceiptReplay`, `DestinationCreditRequiresValidReceipt`, `DecisionConsistency`, `EventuallyReleasedAfterTimeout`, `QuorumRequired`, `NoValueLossAtTermination` y `TerminalStateIrreversibility`.

Los nombres `NoDoubleMint`, `NoValueLoss`, `AtomicCommit` y `TimeoutReleasesFunds` son alias de versiones anteriores.

#### Alcance

- `Next` incluye `Stutter`, por lo que V1 no detecta deadlocks.
- V1 no declara equidad. No respalda afirmaciones de terminación.
- Los perfiles base de RQ1 usan `EnableTimeout = FALSE`. En ellos `Aborted` es inalcanzable y `EventuallyReleasedAfterTimeout` se cumple de forma vacua.
- Las cinco configuraciones de `configs/mutants/` fijan dos shards, una transferencia y dos validadores.

#### Ejecución

```bash
bash scripts/formal/install_tla_tools.sh
make formal-research
```

Para una sola configuración:

```bash
java -cp .formal-tools/tla/1.7.4/tla2tools.jar tlc2.TLC \
  -config specs/tla/configs/3shards-3transfers.cfg specs/tla/CrossShardCommit.tla
```

`scripts/run_formal_checks.sh` solo revisa la estructura de los archivos. No ejecuta TLC.

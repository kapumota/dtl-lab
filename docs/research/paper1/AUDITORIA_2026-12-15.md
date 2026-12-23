### Auditoría del 15 de diciembre de 2026

Base: `2d74dc5` más los parches `0001` y `0002`. Los archivos congelados de la campaña V1 y de V2.2 no se modificaron.

#### Erratas que afectan al artículo

| Id | Hallazgo | Evidencia | Tratamiento |
|---|---|---|---|
| E1 | El mutante TLC `CommitAfterAbort` figura con objetivo `DecisionConsistency`, pero la configuración ejecutada solo comprueba `TerminalStateIrreversibility` | `cases.json` y `commit-after-abort.cfg` en `248ff93` y `6cd88c3` | Corregido en el manuscrito. Matriz posterior de 70 celdas |
| E2 | Los cinco mutantes TLC corrieron con 2 shards, 1 transferencia y 2 validadores, no con el perfil medium | `scientific_executor.py` usa la CFG versionada | Corregido en el manuscrito. Mismo veredicto en ambos tamaños |
| E3 | El parser de TLC aceptaba cualquier fallo del proceso como mutante detectado | `parse_tlc_results.py` | Exige código 12 y la propiedad nombrada. Tres pruebas nuevas |
| E4 | Un `Error` de la JVM durante el commit evitaba el rollback. El total pasaba de 100 a 40 | `AuditRegressionTest` A11 | Corregido. Ningún experimento archivado inyectó un `Error` |
| E5 | El mutante `skips-source-unlock` modificaba `abort` y no `timeout` | `test_timeout_mutants.sh` | Ancla corregida. Los tres mutantes se detectan |

Comprobación pendiente sobre los datos crudos de Zenodo: en las diez tareas medidas `RQ2-TLC-MUTANTS__tla-mutant-commit-after-abort`, el campo `violated_property` debe decir `TerminalStateIrreversibility`. Los datos crudos no se consultaron en esta auditoría.

#### Defectos de software corregidos

| Prueba | Defecto |
|---|---|
| A01 | `admit` aceptaba transacciones con firma ajena |
| A02 | `admit` rechazaba hijas de un padre pendiente, por lo que CPFP no era posible |
| A03, A04 | RBF dejaba descendientes imposibles de confirmar y no compensaba sus fees |
| A06, A07, A08 | Un bloque lateral vaciaba la mempool, una reorganización perdía transacciones y los gastos en conflicto permanecían |
| A09 | Selfish mining no seguía a Eyal y Sirer. El error llegaba a 0.10 de ingreso relativo |
| A12 | `totalValue` desbordaba en silencio |
| A13 | La métrica de la penúltima ronda usaba una propuesta que nadie recibió |

También se corrigió lo siguiente.

- La compilación fallaba en entornos sin UTF-8. Ahora `javac` recibe la codificación.
- `make validate` fallaba sin acceso a Maven Central.
- Siete pruebas de G1 y G2 no se ejecutaban en CI.
- La propiedad de doble gasto pasaba aunque no se aceptara ninguna transacción.
- La CLI devolvía cero ante una orden desconocida o una defensa fallida.
- Los scripts formales fallaban si la JVM anteponía un aviso.

#### Resultados formales nuevos

- Perfil RQ1 large exacto, con simetría: 104966 estados distintos, siete propiedades sin violación.
- Perfil large con timeout y retraso, con simetría: 379063 estados distintos. Coincide con el log del 10 de diciembre. La cifra de 117818 citada antes no se reprodujo y no debe usarse.
- V2.2 rechaza tres de las cinco historias Java. Una acción de restauración las admite, no añade estados alcanzables y viola `TerminalStable`.

Los archivos están en `scripts/research/paper1/postfreeze/evidence/2026-12-15/`.

#### Sonda exploratoria del 16 de diciembre

Se agregó un paso de reinicio a 86 configuraciones públicas de `tlaplus/Examples`. 39 no declaran ninguna propiedad capaz de detectarlo. De las 22 detecciones en configuraciones que dependen de vivacidad, 16 desaparecen cuando el reinicio ocurre una sola vez. Es evidencia exploratoria, posterior a la campaña. Detalles en `scripts/research/paper1/exploratory/reset_probe/`.

#### Límites conocidos

- Una transferencia abortada o vencida no puede reenviarse con los mismos datos, porque su identificador se deriva del contenido.
- El quorum cuenta validadores e ignora `weight`.
- El rollback es local y no sobrevive a la caída del proceso.

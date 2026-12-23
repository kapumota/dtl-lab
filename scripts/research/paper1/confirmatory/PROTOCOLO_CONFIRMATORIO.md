# Protocolo confirmatorio. ¿Detectan las especificaciones TLA+ que un paso se deshaga?

Estudio externo para el Paper 1 de DLT-Lab. Versión 5, 18 de diciembre de 2026. Responsable, César Jesús Lara Ávila.

**Estado. Adaptado a un solo autor. El instrumento está construido y validado. El corpus y la selección de modelos están fijados. No se ha ejecutado ningún modelo del corpus.**

## 1. Objetivo

El Paper 1 muestra en un solo sistema que una campaña puede aprobar todas sus comprobaciones sin ver que la implementación deshace un efecto. Este estudio mide con qué frecuencia ocurre algo comparable en especificaciones escritas por otros.

El piloto del 16 de diciembre usó 86 configuraciones de ejemplos públicos y sirvió para formular las preguntas. Sus datos no se suman a los de este estudio.

## 2. Preguntas

| **Id** | **Pregunta**                                                                                                                 | **Medida**                                               |
|--------|------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------|
| C1     | ¿Qué proporción de especificaciones no detecta, con sus propias propiedades, que un paso se deshaga una vez?                 | Principal. Promedio por proyecto, con intervalo del 95 % |
| C2     | Entre las que dependen de vivacidad, ¿cuántas detecciones se pierden cuando el paso se deshace una sola vez y no sin límite? | Secundaria. Diferencia pareada                           |
| C3     | ¿Cuántas especificaciones tienen una implicación cuyo antecedente nunca se alcanza con sus constantes?                       | Secundaria. Proporción                                   |

**C1 y C3 no dependen de juicios del autor.** El veredicto lo da TLC. C2 usa una clasificación automática con reglas publicadas.

**No se formula como hipótesis que las invariantes de estado fallen en detectar el cambio.** Es una consecuencia lógica. El cambio solo lleva a estados que ya eran alcanzables.

## 3. Corpus

## 3.1 Estrato B, proyectos de ingeniería. Estrato principal

Entra todo repositorio público que cumpla las cuatro condiciones.

- Contiene al menos un módulo TLA+ con un archivo de configuración de TLC escrito por el propio proyecto. Los archivos que genera Toolbox no cuentan.

- La especificación describe un sistema, protocolo o componente con implementación, o que el proyecto declara destinado a tenerla.

- No es material didáctico ni un conjunto de pruebas de las herramientas TLA+.

- Declara una licencia.

Los repositorios salen de dos fuentes. La primera es la lista inicial de 28, armada con conocimiento previo. La segunda es la búsqueda pública de GitHub, language:TLA stars:\>=20, consultada el 18 de diciembre de 2026, que devolvió 67. Siete están en ambas. Se aplicaron las condiciones a los 88.

| **Resultado del filtro** | **Repositorios** | **Porcentaje** |
|--------------------------|------------------|----------------|
| Incluidos                | 16               | 18 %           |
| Excluidos                | 72               | 82 %           |

El filtro automático usó nombres de archivo, licencia y la presencia de SPECIFICATION o INIT en cada configuración. Las condiciones sobre el tipo de proyecto se juzgaron con la descripción pública y el README. El archivo corpus_88.csv contiene los 88 con su motivo.

**Selección de modelos.** La hace un programa con semilla 20261216. Toma hasta 20 especificaciones por proyecto y, de cada una, sortea hasta 5 configuraciones. Se prueban en ese orden hasta reunir 3 utilizables. Así, una configuración que el propio proyecto escribió para fallar no agota el cupo.

| **Selección**              | **Cantidad** |
|----------------------------|--------------|
| Proyectos                  | 16           |
| Especificaciones           | 118          |
| Configuraciones candidatas | 182          |

**Módulo de cada configuración.** Es el que tiene su mismo nombre. Si no existe, el único módulo de la carpeta que define todo lo que la configuración menciona. Si hay varios, se usan las constantes y el nombre. Si la duda persiste, se omite. Ocurrió con 96 configuraciones, 95 de ellas de linux-formal.

**Se omiten** las carpetas marcadas como antiguas u obsoletas, las configuraciones que validan trazas y las que genera Toolbox. De DistCompiler/pgo entra solo la carpeta systems.

## 3.2 Estrato A, ejemplos públicos

Son las 76 configuraciones de tlaplus/Examples que el piloto no pudo analizar. Se ejecutan después del estrato B, con un límite de 12 horas, y se informan aparte. No intervienen en la decisión. Este estrato no es ciego del todo, porque el piloto ya registró los nombres y el tipo aproximado de sus propiedades.

## 3.3 Por qué no se usa TLA+-Bench como corpus principal

TLA+-Bench reúne 403 modelos verificados de 13 repositorios. De ellos, 224 provienen de los repositorios de Apalache y TLC y 123 de tlaplus/Examples. Solo 15 vienen de dos proyectos de ingeniería, CCF y PingCAP. PingCAP ya está en el corpus y CCF retiró sus modelos TLA+. La parte consultada del artículo no aclara si las configuraciones son de los autores originales.

## 4. Intervención

**Principal. Deshacer una vez el último paso.** Se añade una variable que recuerda el estado anterior y una acción que vuelve a él una sola vez. La configuración del sistema no cambia, a diferencia del reinicio del piloto.

> VARIABLES prev, used
>
> UInit == Init /\\ prev = vars /\\ used = FALSE
>
> UStep == Next /\\ UNCHANGED used
>
> /\\ prev' = IF vars' = vars THEN prev ELSE vars
>
> Undo == /\\ ~used /\\ prev \# vars
>
> /\\ vars' = prev /\\ used' = TRUE /\\ UNCHANGED prev
>
> USpec == UInit /\\ \[\]\[UStep \\ Undo\]\_\<\<vars, prev, used\>\> /\\ Fairness

Un paso que no cambia nada no cuenta como último paso. El instrumento añade dos simplificaciones que no alteran los veredictos. Deja de actualizar prev después del retroceso y lo vacía, para no multiplicar estados.

Fairness conserva las condiciones originales, sobre las acciones originales. La variable vars reúne todas las variables del módulo. La igualdad vars' = prev se escribe variable por variable, porque TLC no la evalúa de otra forma.

**Secundaria para C2.** La misma acción sin el límite de una vez.

**Para C3.** Por cada implicación de una invariante, también las anidadas en un consecuente, se comprueba si su antecedente se alcanza. Se omiten las que están dentro de una disyunción, un condicional o un cuantificador existencial. Se usa el modelo original, sin modificar, y solo si su búsqueda fue completa. Todos los antecedentes de una configuración comparten un límite de 10 minutos.

## 5. Ejecución

- Una versión fijada de TLC para todo el corpus, revisión 7c00e6c, incluida en el paquete de registro. Constantes, restricciones y opciones del propio proyecto, sin reducirlas.

- Límite de 10 minutos y 8 GiB por ejecución de TLC, y de 72 horas para el estudio completo.

- Se alterna entre proyectos. Primero una especificación de cada uno, luego la segunda, y así. Si se cumplen las 72 horas no empieza otra configuración, y las pendientes se informan como no ejecutadas.

- **Búsqueda parcial.** Si el modelo original agota el límite sin mostrar errores, se conserva, pero solo con veredictos que no exigen recorrer todos los estados. Sin propiedades temporales el cambio no se detecta, por lógica. Con ellas cuenta como detección solo si el contraejemplo incluye el paso deshecho. En los demás casos el resultado es desconocido.

- VIEW se desactiva en el modelo modificado. La simetría se desactiva si hay propiedades de vivacidad.

- Cuenta como detección solo la violación de una propiedad declarada. Un bloqueo, un error de la herramienta o un límite agotado no cuentan.

- Si el modelo original solo falla por un bloqueo, se repite sin esa comprobación y se anota. Muchos proyectos ejecutan TLC con esa opción.

- Si una invariante falla en el modelo modificado, se trata como error del instrumento, porque contradice la consecuencia lógica de la sección 2.

| **Situación**                                                         | **Tratamiento**                                        |
|-----------------------------------------------------------------------|--------------------------------------------------------|
| El modelo original falla, o no llega a calcular sus estados iniciales | Se excluye y se informa la causa                       |
| El modelo modificado agota el límite sin violación                    | Resultado desconocido. No cuenta como no detectado     |
| Todo paso deshecho ya estaba permitido por el modelo                  | Mutante equivalente. Sale del denominador y se informa |
| El paso nunca se llega a deshacer                                     | Fallo del instrumento. Se excluye y se informa         |

## 6. Clasificación de las propiedades

La clase sirve para C2 y para describir el corpus. La asigna el programa a partir de la forma de la fórmula, después de sustituir las definiciones.

| **Clase**      | **Criterio. Se aplica la primera que se cumpla**                   |
|----------------|--------------------------------------------------------------------|
| R refinamiento | Es o contiene la especificación completa de otro modelo            |
| M mixta        | Conjunción de partes de clases distintas                           |
| V vivacidad    | Exige que algo ocurra alguna vez                                   |
| T transición   | Limita los cambios permitidos, o exige que algo cierto siga cierto |
| E estado       | Cada estado alcanzado se juzga por separado                        |
| O              | El programa no puede decidir. Se informa aparte                    |

- **Control del autor.** El autor clasifica una vez, a ciegas, las 78 propiedades del piloto. Se informa su acuerdo con el programa. No se mide la consistencia del autor consigo mismo y se declara como limitación.

- **Muestra externa, opcional.** Una persona que lea TLA+ clasifica unas 25 propiedades elegidas al azar. Se informa el acuerdo con su intervalo.

- **Si el acuerdo con el programa es menor de 0,61 de kappa,** se corrigen las reglas antes del registro. Después del registro no se cambian.

- El acuerdo entre el autor y el programa no se presenta como acuerdo entre dos evaluadores.

Las invariantes declaradas como INVARIANT no se clasifican. TLC solo admite ahí predicados de estado.

## 7. Análisis

- **Unidad.** La especificación. Detecta si al menos una de sus configuraciones detecta.

- **C1.** Se calcula la proporción sin detección en cada proyecto y luego el promedio entre proyectos. El intervalo usa remuestreo por proyecto, con 10 000 repeticiones y semilla 20261216.

- **Posible sesgo.** La búsqueda parcial deja más resultados desconocidos en los modelos que declaran propiedades temporales. Por eso la decisión exige cumplir también el caso más desfavorable, que cuenta todo desconocido como detección.

- **Sensibilidad.** Se repite solo con búsquedas completas. Se repite con los resultados desconocidos contados primero como detección y luego como no detección. También con un voto por proyecto, por mayoría estricta e intervalo de Wilson, y agrupando por autor, porque cinco de los 16 proyectos son de la misma persona.

- **C2 y C3.** C2 se calcula sobre las configuraciones con vivacidad y sin propiedades de acción ni refinamiento. En C3 cuenta la especificación cuyo antecedente no se alcanza en ninguna de sus configuraciones. Solo estimaciones e intervalos, sin pruebas de significación.

- Los estratos A y B y el piloto no se combinan.

## 8. Criterio de decisión

| **Resultado en el estrato B**                                                                                | **Consecuencia**                                                                                   |
|--------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| Al menos 12 proyectos utilizables y límite inferior de C1 mayor que 1/3, también en el caso más desfavorable | El patrón se repite. El estudio pasa a ser la parte central y se prepara el envío a una revista Q2 |
| Al menos 12 proyectos y límite inferior de 1/3 o menos                                                       | No se confirma. Se publica el resultado y se retira la generalización                              |
| Menos de 12 proyectos, o el resultado depende de los desconocidos                                            | No concluyente. Se informa como estudio exploratorio ampliado, destino Q3                          |

El umbral de 1/3 es una convención de este protocolo. Indica que el problema no es marginal. Con 12 proyectos y un voto por proyecto, el intervalo de Wilson lo supera si al menos 8 no detectan.

**Tamaño deseable.** Si la proporción real fuera de 65 %, la probabilidad de confirmar sería de 58 % con 12 proyectos, 75 % con 15 y 88 % con 20. Hoy hay 16, y algunos pueden quedar fuera al ejecutar.

**Los tres resultados se publican.** Una proporción alta no prueba que las especificaciones tengan defectos. Muestra que aprobar sus comprobaciones no informa sobre ese comportamiento.

## 9. Integridad

- El protocolo, los scripts y la lista del corpus se registran con fecha en un depósito público antes de la primera ejecución.

- El instrumento ya se validó con casos de respuesta conocida y con el piloto. El anexo B resume el resultado.

- Todo cambio posterior se anota con fecha, motivo y lo que ya se había visto.

- No se abren las propiedades del estrato B antes del registro. El filtro solo mostró rutas de archivos, licencias y descripciones de los README. El README de leaderless-log-protocol menciona que declara propiedades de seguridad y vivacidad, sin detallarlas. El programa de selección lee los nombres declarados para identificar el módulo, pero no los muestra ni los guarda.

- El uso de un asistente de IA en el protocolo, el instrumento y los scripts se declara en el artículo.

- Si se consulta a autores de especificaciones, se hace después del análisis y se cita su opinión solo con permiso.

## 10. Amenazas conocidas

- Los repositorios públicos no representan las especificaciones privadas de la industria.

- Deshacer un paso puede ser legítimo en algunos sistemas. El resultado mide sensibilidad, no calidad.

- Cinco de los 16 proyectos comparten autor, y su estilo puede influir en el resultado.

- Las condiciones sobre el tipo de proyecto las juzgó una sola persona con ayuda de un asistente de IA. La lista con motivos permite revisarlas.

- Los modelos grandes pueden quedar fuera por tiempo, lo que favorece a los pequeños.

- Un solo autor diseña, ejecuta e interpreta. El registro previo, los veredictos automáticos y la lista pública de exclusiones reducen ese sesgo, pero no lo eliminan. Se declarará como limitación.

## 11. Secuencia

1.  Completar la ronda única de clasificación y compararla con el programa.

2.  Registrar el paquete en Zenodo, con la respuesta original de la búsqueda y la clasificación del autor.

3.  Ejecutar el estudio.

4.  Analizar, aplicar el criterio de decisión y revisar el manuscrito.

## 12. Valores adoptados

Rigen los siguientes valores, salvo que el autor los cambie antes del registro.

| **Parámetro**                               | **Valor**                                  |
|---------------------------------------------|--------------------------------------------|
| Umbral para afirmar que el patrón se repite | Límite inferior mayor que 1/3              |
| Mínimo de proyectos utilizables             | 12                                         |
| Límite por proyecto                         | 20 especificaciones                        |
| Configuraciones por especificación          | 3 utilizables, con un máximo de 5 intentos |
| Límite por ejecución                        | 10 minutos y 8 GiB                         |
| Límite del estudio                          | 72 horas                                   |
| Rondas de clasificación del autor           | Una                                        |
| Muestra externa                             | Opcional, unas 25 propiedades              |

## Anexo A. Corpus filtrado

## A.1 Incluidos

| **Repositorio**                        | **Commit**   | **Qué describe**                              |
|----------------------------------------|--------------|-----------------------------------------------|
| afonsonf/ceph-consensus-spec           | 9000a6dea1e1 | Consenso de Ceph                              |
| brauner/linux-formal                   | 0b528ea14951 | Núcleo de Linux, VFS                          |
| cockroachdb/cockroach                  | 11147ab57483 | CockroachDB                                   |
| etcd-io/raft                           | 2acdff9d79e3 | Raft de etcd                                  |
| hao-ai-lab/veriserve                   | 8345c9c9da1e | Servidor de modelos de lenguaje               |
| mitchellh/tlaplus-radix-tree           | de8be53bca43 | Biblioteca go-immutable-radix                 |
| mongodb/mongo                          | eabf4d13c003 | Replicación y fragmentación de MongoDB        |
| openlakestream/leaderless-log-protocol | df7a398718dc | Registro sin líder usado en Ursa              |
| pingcap/tla-plus                       | 89c2a393da2e | TiDB y TiKV                                   |
| tezedge/tezedge-specification          | bd4538407bd5 | Nodo TezEdge                                  |
| Vanlightly/bookkeeper-tlaplus          | fe199dc717b5 | Apache BookKeeper                             |
| Vanlightly/kafka-tlaplus               | 3950008779f5 | Algoritmos de Kafka                           |
| Vanlightly/raft-tlaplus                | 69ad9d6092f1 | Raft y variantes, incluido KRaft              |
| Vanlightly/s3-wal-collection           | 35fdc537af4d | Registros WAL sobre almacenamiento de objetos |
| Vanlightly/table-formats-tlaplus       | 6ba20c1291b6 | Apache Hudi y Delta Lake                      |
| DistCompiler/pgo                       | 401674a6901d | Sistemas generados con PGo                    |

## A.2 Casos dudosos y decisión

| **Repositorio**                     | **Motivo de la duda**                                                      | **Decisión** |
|-------------------------------------|----------------------------------------------------------------------------|--------------|
| dgpv/SASwap_TLAplus_spec            | Diseño de contrato que puede implementarse, sin implementación declarada   | Excluido     |
| DistCompiler/pgo                    | Es una herramienta, pero incluye sistemas generados con ella               | Incluido     |
| dranov/raft-tla                     | Variante de Raft, sin implementación declarada                             | Excluido     |
| elastic/elasticsearch-formal-models | Sistema real, con modelos de Toolbox y sin archivos de configuración       | Excluido     |
| lorin/futex-tla                     | Modela futex a partir de artículos, sin declarar una implementación        | Excluido     |
| Starydark/PaxosStore-tla            | Describe PaxosStore, pero solo tiene configuraciones generadas por Toolbox | Excluido     |
| Vanlightly/vsr-tlaplus              | Protocolo tomado de un artículo, sin implementación declarada              | Excluido     |

Se aplicaron las condiciones al pie de la letra. El autor aprobó estas decisiones el 18 de diciembre de 2026.

## A.3 Excluidos

| **Motivo**                                      | **Repositorios** |
|-------------------------------------------------|------------------|
| Sin configuración de TLC                        | 25               |
| Sin licencia                                    | 12               |
| Sin módulos TLA+ en la versión actual           | 12               |
| Material didáctico                              | 7                |
| Herramienta o conjunto de pruebas               | 6                |
| No describe un sistema, o no se puede comprobar | 3                |
| Ejemplos públicos                               | 1                |
| Casos dudosos excluidos                         | 6                |

**Sin licencia, pero con las demás condiciones.** will62794/logless-reconfig, mongodb-labs/vldb25-dist-txns, vignesh07/clawdbot-formal-models, rafaelfranca/rails-formal, will62794/mongo-repl-tla-models y spacejam/tla-rust. Podrían entrar si sus autores lo autorizan antes del registro.

**CCF.** La versión actual ya no contiene TLA+. Usar una versión anterior exigiría una regla común para todos los proyectos, y no se propone.

## Anexo B. Validación del instrumento

| **Prueba**                                | **Resultado**                                                                                |
|-------------------------------------------|----------------------------------------------------------------------------------------------|
| 14 modelos pequeños de respuesta conocida | 14 de 14 correctos                                                                           |
| 3 modelos que no caben en el límite       | 3 de 3 correctos. Uno por cada veredicto posible con búsqueda parcial                        |
| DLT-Lab V2.2                              | 7 035 estados y detección, como en el Paper 1                                                |
| DLT-Lab V1 pequeño                        | Antecedente de la propiedad P4 no alcanzado, como en el Paper 1                              |
| 86 configuraciones del piloto             | 86 sin errores, con los mismos veredictos en cuatro corridas, la última con la versión final |
| Invariantes en el modelo modificado       | Ninguna falló en las 39 configuraciones que declaran invariantes y propiedades temporales    |
| Antecedentes extraídos del piloto         | 59 de 60 implicaciones, revisadas a mano. La restante está en una disyunción y se omite      |

La validación dio también resultados exploratorios. Deshacer un paso una vez no se detecta en 63 de las 86 configuraciones ni en 28 de las 40 familias. **Solo 1 de las 33 configuraciones con implicaciones tiene un antecedente no alcanzado.** Es posible que C3 no confirme que esa brecha sea frecuente.

## Anexo C. Huellas SHA-256

undo.py, instrumento

> 27fa8b998969d6e5625173b5377a9e5b71ef92071126053f5f83e5fd4a61b391

seleccionar.py

> e534f30c46818b4e84245fae872e0e7f8606c43eaa18690c3c295fec0fb088c2

ejecutar.py

> 6a1929f40afce4b5058893b99008580b077eef95127d2639841c07a8ae5b91e1

analizar.py

> 916e7bed8336d903d60669eae7bad294580eb698e3e14a702585f81ccfe1b4ad

comparar.py

> a0af683e03d1134e8a9202cf9d96bf892e09746e54742e5d19308bbc5bead5c5

correr_todo.sh

> 852cd0c666b7475bd8a86dbb00bb0fd5cf9bb80c01b5a5680f13205ed9cd4683

corpus_88.csv

> 68ea97d11b9e109578385472c104d37d67b26d8c14932459e78afd9bcb8bba7d

corpus_16.csv

> 16cb2391eb0f527874d664c2519b31efb91c194319f5d39fb704ea80965b90dc

lista.csv, selección

> 9921bb1c3fb06e6e0b7e3fe87e8918c81a1da0529d80057ef8c482023e580c17

tla2tools.jar

> b6cd3c359d6b9f5ee8af6699fb8e0e87606cbbff644954fbe79fd8f4b68da6f7

CommunityModules-deps.jar

> 60d010f11a2711cd9848d52add7cee0493e235e6b67f00b078c594626cf48eb8

items.json, propiedades de la planilla

> 87229a9633e2e6f33af1506926a6dbab2f15a13effefd2d6b997feeb210b671c

clave_NO_COMPARTIR.json, reservada

> fddf01a88d13cbae7728403a98c4b5500f43672784d71b411c6662d4f7e0398c

clases_programa.csv, reservado

> 49da7c3f112cd294b9e7f442ff69c1b05f363fad04b8acbca6d399b1355c73e1

## Referencias

TLA+-Bench, arXiv 2607.23425. tlaplus/Examples, commit 59fd4c8af32d. Piloto, carpeta piloto de este paquete.

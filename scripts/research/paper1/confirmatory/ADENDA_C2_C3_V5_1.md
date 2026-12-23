# Adenda previa al registro v5.1 (23 de diciembre de 2026)

Estado: enmienda del instrumento antes del registro y antes de ejecutar el corpus confirmatorio. La adenda es parte normativa del protocolo v5 y prevalece únicamente en C2, C3, las huellas de los programas modificados y sus pruebas. El DOCX/PDF v5 se conserva como documento histórico; sus demás reglas siguen vigentes. El autor debe aprobar la adenda antes de publicar el registro. No es un registro ya publicado.

## C2. Elegibilidad por componentes

Se conserva la clasificación R/M/V/T/E/O y su ronda ciega de 78 propiedades. La etiqueta M no es evidencia de vivacidad por sí sola. Por propiedad, el instrumento inspecciona las conjunciones y las definiciones temporales expandidas por el mismo clasificador: se requiere al menos un componente V, ninguna propiedad de acción (T o patrón de acción explícito aun dentro de una parte con vivacidad) ni refinamiento (R). Si una propiedad no se puede clasificar (O), y no hay exclusión positiva, la elegibilidad es desconocida. Se registra `c2_eligible` (si/no/desconocido). La regla se aplica a configuraciones utilizables no equivalentes; el cálculo pareado, el intervalo de Wilson y C1 no cambian. Se informan las exclusiones y los desconocidos. La clasificación sigue siendo sintáctica y no garantiza reconocer toda fórmula TLA+ arbitraria o todas las sustituciones de operadores.

## C3. Identidad y comprobación

Se conserva la extracción de implicaciones y los límites de v5. Cada antecedente identificado recibe SHA-256 de una serialización JSON del módulo definidor, nombre de invariante, ordinal en esa invariante y ruta exacta (incluidos cuantificadores y condiciones previas). La identidad se compara solo dentro de un mismo par proyecto/especificación. Se guarda `c3_details` con identidad, ruta íntegra, estado, motivo y log TLC cuando existe. No se utiliza `unreached_text` truncado para agregar resultados.

Se comprueba el modelo original y únicamente cuando UBase terminó con rc=0. Un contraejemplo específico de UWit (rc=12, o rc=151 y mensaje exacto de invariante constante falsa) indica alcanzado; rc=0 indica no alcanzado; los demás resultados, el presupuesto agotado y las búsquedas parciales son desconocidos. Una definición de invariante no resuelta marca inventario incompleto. La extracción sigue limitada a las formas contempladas en v5; inventario completo significa que las definiciones se resolvieron, no cobertura de toda la semántica TLA+.

Por especificación y sobre todas las filas producidas por el plan de ejecución (incluidas las explícitamente no ejecutadas por presupuesto), se define:

- **Sí**: existe un mismo identificador no alcanzado en todas las filas, con inventarios resueltos en todas.
- **No**: el inventario está resuelto en todas las filas y cada identificador observado fue alcanzado en al menos una fila.
- **Desconocido**: cualquier otra situación con al menos un antecedente identificado, incluida su ausencia en alguna configuración, un fallo de inventario o un resultado inconcluso que impida decidir.
- **Sin antecedentes**: no se extrajo ninguno y todos los inventarios se resolvieron.
- **Sin inventario**: no se extrajo ninguno y existe una fila sin inventario resuelto.

No se extiende el enunciado a configuraciones no seleccionadas ni a candidatas omitidas por la regla original de tres utilizables. Se informa el número en cada estado, la proporción e intervalo Wilson entre concluyentes y el intervalo de sensibilidad [sí/N,(sí+desconocido)/N] sobre especificaciones con antecedentes identificados. Las especificaciones sin inventario se informan separadamente; la sensibilidad no cubre antecedentes que nunca pudieron extraerse. Los estratos A y B se mantienen separados. Los CSV antiguos carecen de identidades y se rechazan; no se reconstruyen por heurística.

## Preservación y validación

El corpus, selección, semillas, límites, clases de la ronda ciega, umbral de kappa, criterio de C1, evidencia histórica y parche Git 0010 no cambian. Los casos artificiales solo son regresiones del instrumento, no datos científicos. No se abrió el contenido del archivo reservado ni se ejecutó el corpus confirmatorio. El nuevo manifiesto SHA256SUMS.txt sustituye las huellas de los dos programas del anexo C de v5. Los ficheros históricos de validación corresponden al instrumento anterior y no constituyen evidencia de esta enmienda.

| Archivo | SHA-256 v5.1 |
|---|---|
| `programa/undo.py` | `81ffbff5f14d3384ac1d265f4e7a03ae0f68f292448f243fbd3cd83bf5829a5a` |
| `programa/analizar.py` | `88dd6c114ad79f965dc43cc0ae151dc0308f8c2b60ca04951bd07a6aac9df619` |
| `tests/test_c2_c3.py` | `94e70ecdd3fc6cdd7a9dcb08685e02073de611367abe42135396fa8a919e1a9d` |

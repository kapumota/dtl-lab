### Piloto exploratorio. Transiciones de reinicio en tlaplus/Examples

Escrito antes de ejecutar. No forma parte de la campana V1 ni modifica sus denominadores.

- Corpus: tlaplus/Examples, commit 59fd4c8af32d7e4d6787a5547a8955a0e0aa893e.
- Inclusion: modelos con `mode = exhaustive search`, `result = success` y runtime declarado de hasta 20 s.
- Mutacion: `Next` pasa a `Next \/ Init'`. La equidad original no cambia.
- Limite: 90 s por ejecucion de TLC, un worker.
- Detectado: TLC termina con codigo 10 a 13. Otro codigo distinto de 0 es error y se excluye.
- Validez: el modelo base debe pasar. Si el mutante pasa, sus estados distintos deben igualar a los del base.
- Control: se registra si el modelo original ya permite regresar a `Init` desde un estado no inicial.
- Se informan todos los excluidos con su motivo. La unidad es la configuracion y tambien se agrega por especificacion.
- Expectativa: las suites sin PROPERTY no detectan. Es una consecuencia logica, no una hipotesis empirica.
- Pregunta empirica: que proporcion declara propiedades capaces de detectar y cuantas detectan.
- Enmienda antes de obtener datos: runtime `unknown` se trata como mayor de 20 s y se informa como excluido.
- Enmienda 2. La corrida 2 no produjo ningun veredicto. TLC no evalua `Init'` como asignacion. La mutacion se genera ahora enumerando los estados iniciales con `-dump` y asignandolos uno a uno. La semantica es la misma. Limite de 500 estados iniciales.
- Enmienda 2. Se agrega un sustituto local de `TLAPS.tla` con nombres de tacticas. No afecta a TLC, que ignora las pruebas.
- Enmienda 2. Si la especificacion compone otra, por ejemplo `LiveSpec == Spec /\ ...`, se muta la interna.
- Analisis agregado DESPUES de ver la corrida 3. Control positivo de que el reinicio ocurre en los sobrevivientes (control.py).
- Analisis agregado DESPUES de ver la corrida 3. Variante con un unico reinicio (once.py), para separar deteccion real de deteccion por repeticion infinita.

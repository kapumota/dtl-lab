### Estudio confirmatorio sobre especificaciones externas

Estado. Protocolo, corpus, selección e instrumento fijados. Sin resultados del corpus. Las reglas están en `PROTOCOLO_CONFIRMATORIO.md`.

El paquete que se registra en Zenodo contiene estos mismos archivos, más TLC y CommunityModules en `herramientas/`. `ejecutar_registrado.sh` se ejecuta desde ese paquete, porque comprueba sus huellas y el DOI. Los lanzadores usan la estructura de carpetas del paquete, no la del repositorio.

Para comprobar solo el instrumento.

```bash
python3 -I check_known_answers.py "/ruta/tla2tools.jar:/ruta/CommunityModules-deps.jar"
```

| Archivo | Contenido |
|---|---|
| `undo.py` | Deshace el último paso y mide si las propiedades declaradas lo detectan |
| `seleccionar.py`, `ejecutar.py`, `analizar.py`, `tabla_tex.py` | Selección, ejecución, análisis y tabla del manuscrito |
| `comparar.py`, `extract.py`, `sheets.py` | Clasificación a ciegas del autor |
| `corpus/`, `seleccion/` | 88 repositorios considerados, 16 incluidos y 182 configuraciones |
| `known_answer/`, `validation/` | Casos de respuesta conocida y validación |

El autor no debe abrir `corpus_163.csv` ni la salida de `extract.py` antes de terminar la clasificación.

### Actualización del protocolo v5.1

La adenda ADENDA_C2_C3_V5_1.md prevalece sobre el protocolo
v5 en las reglas de elegibilidad C2 y agregación C3.

Las pruebas de regresión se ejecutan mediante:

    python3 -m unittest discover -s tests -v

El estudio confirmatorio permanece pendiente de registro
y ejecución.

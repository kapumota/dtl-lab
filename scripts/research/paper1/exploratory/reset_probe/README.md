### Sonda exploratoria de reinicio sobre especificaciones TLA+ públicas

Evidencia de la sección "Beyond One System" del manuscrito. Es posterior a la campaña congelada `paper1-q3-v1` y no modifica sus denominadores.

Requiere JDK 17, un clon de `tlaplus/Examples` en el commit `59fd4c8af32d7e4d6787a5547a8955a0e0aa893e`, `tla2tools.jar` y `CommunityModules-deps.jar`. Los hashes usados están en `evidence/2026-12-16/JARS.sha256`. El hash de `PROTOCOLO.md` en ese archivo corresponde a la versión previa a las enmiendas. Ambos JAR son compilaciones de desarrollo, por lo que una descarga posterior puede diferir.

```bash
CP="/ruta/tla2tools.jar:/ruta/CommunityModules-deps.jar"
python3 -I corpus.py /ruta/Examples "$CP" /ruta/salida 90
python3 -I control.py /ruta/salida "$CP"
python3 -I once.py /ruta/salida "$CP" once.csv
```

| Archivo | Contenido |
|---|---|
| `PROTOCOLO.md` | Reglas previas, enmiendas y análisis agregados después de ver los datos |
| `evidence/2026-12-16/resultados.csv` | 86 configuraciones utilizables |
| `evidence/2026-12-16/corpus_163.csv` | Todas las elegibles, con el motivo de exclusión |
| `evidence/2026-12-16/once.csv` | Variante con un único reinicio |
| `evidence/2026-12-16/control.log` | Control de que el reinicio ocurre |

`SpanTreeRandom.cfg` figura como `ok` en `corpus_163.csv` y se excluyó después, porque su constante aleatoria cambia entre corridas.

`TLAPS.tla` es un sustituto local con nombres de tácticas. No contiene pruebas.

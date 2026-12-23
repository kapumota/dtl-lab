### Ejecuciones del 15 de diciembre de 2026

Entorno: Linux x86_64 virtualizado, 2 CPU, OpenJDK 17.0.21.1.

| Herramienta | SHA-256 | Origen |
|---|---|---|
| TLC 1.7.4 | `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88` | Release de GitHub. Coincide con la campaña |
| Alloy 6.2.0 | `6b8c1cb5bc93bedfc7c61435c4e1ab6e688a242dc702a394628d9a9801edb78d` | Release de GitHub. **No coincide** con el JAR de Maven Central fijado en la campaña |

Maven Central no era accesible. Por esa diferencia, `make paper1-all` no se ejecuto completo y sus etapas se lanzaron por separado. Las rutas `log` de los CSV se refieren a salidas locales no versionadas. Los tiempos no son comparables con RQ4.

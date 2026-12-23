### Resultados de investigación

Este directorio recibe salidas generadas. Git solo conserva los README, por lo que un clon nuevo no contiene resultados.

| Ruta | Se genera con |
|---|---|
| `formal/` | `make formal-research` |
| `conformance/` | `make conformance-research` |
| `traces/` | `make trace-export` |
| `experiments/` | `make experiment-scientific-smoke` o `make experiment-matrix` |

Los resultados definitivos de la campaña V1 están en [Zenodo](https://doi.org/10.5281/zenodo.24516596), con su manifiesto SHA-256. `reports/` es distinto y contiene salidas de las demostraciones.

#### Reglas

- Conservar los datos crudos y generar los derivados con scripts.
- Registrar hashes, versiones y configuración.
- No editar cifras a mano.
- Separar los resultados piloto y los posteriores a la campaña de los definitivos.

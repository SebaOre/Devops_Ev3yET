# Examen transversal — Ingeniería DevOps

**Asignatura:** DOY0101 · Duoc UC

**Integrantes:** [Sebastián Orellana](https://github.com/SebaOre) y [Moisés Salinas](https://github.com/MoixesMasc)

**Entrega:** rama [`examen-transversal`](https://github.com/SebaOre/Devops_Ev-2/tree/examen-transversal)

## Aplicación y alcance

La aplicación contiene dos microservicios propios en Python/FastAPI:
**usuarios**, con CRUD y SQLite, y **estadísticas**, que consulta usuarios por
HTTP para calcular totales y dominios. La interfaz está en `frontend/` y se sirve
desde usuarios. Cada servicio tiene su imagen, dependencias fijadas y pruebas.

El examen amplía la entrega del semestre con pruebas dentro de un contenedor,
análisis de secretos e imágenes, publicación trazable en Docker Hub y entrega
automatizada a Kubernetes. El entorno de producción es **simulado y temporal**:
kind ejecuta Kubernetes sobre Docker en el runner de GitHub Actions. La
observabilidad combina Istio, Prometheus, Kiali y un publicador de métricas y
logs de la ejecución hacia CloudWatch. No se requiere mantener un clúster EKS
activo para esta simulación.

La [EP3 entregada el 30 de noviembre](https://github.com/SebaOre/Devops_Ev-2/blob/615963d2cb976d909c3a0738b5e8736f8d125571/README.md)
permanece en `main`, sin incorporar los cambios del examen. Sus capturas y
registros corresponden a esa ejecución histórica.

## Arquitectura de entrega

```mermaid
flowchart TD
    G[Push o pull request] --> T[Pruebas en contenedor y pip-audit]
    G --> S[Gitleaks e identificación de secretos]
    T & S --> Q[SonarQube y Quality Gate]
    Q --> B[Build de usuarios y estadísticas]
    B --> V[Trivy y SBOM: aplicaciones y proxy]
    V --> A[Aceptación en Compose y persistencia]
    A --> H[Publicación Docker Hub por digest]
    H --> R[Revisión del entorno de promoción]
    R --> K[Kubernetes temporal: Istio y aplicaciones]
    K --> E[HPA, mTLS, fallo controlado y recuperación]
    E --> L[Limpieza verificada]
    L --> M[Dashboard de CI y CloudWatch]
    M --> F[Auditoría de entrega]
```

La publicación, CloudWatch y la revisión del entorno se habilitan mediante
configuración de Actions. Un paso omitido conserva ese estado en la auditoría;
no se registra como una publicación o despliegue aprobado. Los pull requests
ejecutan la simulación con el paquete verificado, sin credenciales de publicación
ni AWS.

## Pipeline y controles de calidad

El [workflow del examen](.github/workflows/CI.yml) conserva las ejecuciones por
push a `develop` y pull requests a `main`; también incorpora la rama del examen,
funcionalidades y hotfix. Cada entrega enlaza commit, ejecución, imagen OCI y
SHA-256 del paquete. Las imágenes aceptadas se transfieren entre jobs y se
promueven sin reconstruirlas.

| Etapa | Comprobación aplicada |
| --- | --- |
| Pruebas | Pytest dentro de una imagen de pruebas; cobertura combinada de servicios mínima de 90 %. |
| Dependencias | Locks con hashes y `pip-audit --strict` sobre ambos servicios y el entorno de herramientas. |
| Secretos | Gitleaks sobre el historial y autoprueba con un canario sintético transitorio; reportes redactados. |
| Código | SonarQube con cobertura mínima de 90 % y calificación de seguridad A. |
| Imágenes | Trivy bloquea cualquier hallazgo crítico y los altos con versión corregida; conserva los demás hallazgos y genera SBOM CycloneDX. |
| Aceptación | Frontend, salud, CRUD, comunicación, persistencia al recrear usuarios y eliminación de datos de prueba. |
| Entrega | Kubernetes, enrutamiento de Istio, proxies preparados, escalado y restauración tras una falla HTTP controlada. |
| Auditoría | Estado de todos los jobs obligatorios y SHA-256 de los reportes. Un fallo impide aprobar la entrega. |

Las descargas de herramientas y manifiestos utilizan versiones y hashes
declarados en [`devops/herramientas.json`](devops/herramientas.json).
La [política de calidad](docs/POLITICA_CALIDAD.md) relaciona los controles
automatizados con prácticas de NIST SSDF, sin atribuir una certificación.

## Kubernetes, escalabilidad y seguridad

El [overlay del examen](k8s/examen) configura un plano de control y dos workers,
namespace `examen`, probes, límites, ejecución sin privilegios y raíz de
contenedor de solo lectura. Usuarios utiliza una réplica y un PVC local con
estrategia `Recreate`: se comprueba la persistencia al recrear el pod, pero no
se ofrece alta disponibilidad de la base SQLite ni persistencia al eliminar
el clúster completo.

Estadísticas mantiene dos réplicas distribuidas preferentemente entre nodos,
un presupuesto de interrupción y HPA por CPU de su contenedor, con objetivo
60 %, mínimo dos y máximo tres réplicas. La prueba aplica carga de CPU
controlada, exige el aumento a tres y su posterior reducción a dos, y conserva
los estados del HPA y endpoints. No constituye una prueba de capacidad comercial.

Istio aplica enrutamiento, balanceo y mTLS entre los servicios. La comprobación
exige proxies preparados y tráfico mTLS positivo en Prometheus. Una regla
temporal, limitada a una cabecera de prueba, provoca cinco respuestas HTTP 500;
después se restaura la ruta y se exigen diez respuestas HTTP 200.
La simulación usa certificados kubelet autofirmados para metrics-server;
esta excepción queda limitada al clúster kind aislado.

## Observabilidad y métricas

Prometheus conserva métricas de solicitudes, mTLS y latencia p95; Kiali aporta
el grafo de comunicaciones. Los reportes incluyen pods, eventos, endpoints,
HPA y logs de aplicación y proxies. CloudWatch recibe tiempos de construcción,
cobertura, jobs fallidos, muestras HTTP y CPU/memoria observadas de los nodos,
además de eventos de la ejecución. La alarma de errores HTTP distingue la falla
controlada de los incidentes espontáneos.

El dashboard HTML se genera a partir de la API de Actions y los reportes de la
misma ejecución. La disponibilidad se limita a las comprobaciones HTTP finales;
no representa un SLA ni monitoreo continuo. Una métrica ausente se muestra
como «Sin dato».

## Validación y evidencias

La [validación local dentro de Docker](docs/evidencias/EXAMEN/2026-12-09/validacion-contenedor)
aprobó **96 pruebas** con **99,60 %** de cobertura combinada de líneas y ramas
de los servicios en Linux/Python 3.11.18. Las tres auditorías de dependencias
aprobaron. Las imágenes de aplicaciones y proxy aprobaron la política de Trivy;
los hallazgos no bloqueantes permanecen visibles en el reporte. La aceptación
con Compose verificó CRUD, comunicación y persistencia, y confirmó la limpieza.
Estos registros identifican el árbol de trabajo como `working-tree`, sin
atribuirlo a una ejecución de Actions.
El último [pipeline base aprobado](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48327639121)
corresponde al commit `1f436ee53b6598742ca114367716c8a691365029` y acredita
la base anterior con Compose; sus [reportes](docs/evidencias/EXAMEN/2026-12-09/ci-base-aprobado)
no acreditan las nuevas etapas de Kubernetes o Docker Hub.

La implementación ampliada se valida con una ejecución nueva. Los resultados
integrales, la publicación y la promoción solo se acreditan mediante los
reportes de esa ejecución y su commit. Los artefactos de Actions contienen
JUnit, cobertura, auditorías, análisis de imágenes, SBOM, aceptación, Kubernetes,
publicación, métricas y auditoría de entrega cuando cada etapa se ejecuta.

## Organización y trazabilidad

| Ubicación | Contenido |
| --- | --- |
| `services/usuarios/`, `services/estadisticas/` | Aplicaciones, Dockerfiles y dependencias por servicio. |
| `frontend/` | Interfaz y recursos estáticos. |
| `tests/` | Pruebas unitarias e integración. |
| `devops/` | Automatización de calidad, entrega, seguridad y observabilidad. |
| `k8s/examen/` | Configuración de Kubernetes para el examen. |
| `.github/workflows/` | Pipeline y validación de manifiestos. |
| `docs/evidencias/` | Registros conservados del semestre y del examen. |

Las [convenciones de colaboración](CONTRIBUTING.md) comparan las estrategias
de ramas, explican la separación de la entrega y enlazan pull requests reales.
Los commits nuevos se redactan en español. Las credenciales se mantienen fuera
del repositorio y de los artefactos.

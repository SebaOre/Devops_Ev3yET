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
    H --> R[Aprobación del entorno protegido]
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

## Resultados de la ejecución

El [pipeline 48356246581](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48356246581) finalizó **aprobado** el 9 de diciembre
de 2026. Construyó y verificó el commit `991fd1afc4e5fd4f83fea48e98d2b8286c4f06d4` de
`examen-transversal`. La documentación conserva los reportes de ese commit;
una actualización documental posterior no sustituye la ejecución técnica.

| Comprobación | Resultado observado |
| --- | --- |
| Pruebas en contenedor | 96 aprobadas; cobertura combinada de servicios 99.60 %. |
| Dependencias | Tres auditorías aprobadas, sin vulnerabilidades conocidas en los locks y el entorno de herramientas analizados. |
| Secretos | Historial sin hallazgos; canario sintético rechazado por el detector. |
| SonarQube | Quality Gate aprobado, seguridad A y cobertura superior al mínimo de 90 %. |
| Imágenes | Aplicaciones y proxy aprobaron la política de Trivy; los hallazgos no bloqueantes y sus SBOM permanecen en los reportes. |
| Construcción y escaneo | Etapa completada en 95 segundos, según Jobs API. |
| Aceptación | CRUD, frontend, comunicación y persistencia al recrear usuarios aprobados en Compose y Kubernetes. |
| Docker Hub | Dos imágenes publicadas; sus digests coinciden con la API pública del registro. |
| Kubernetes | Tres nodos; aplicaciones con proxies Istio preparados; métricas mTLS positivas en Prometheus. |
| Escalado | HPA observado en 2 → 3 → 2 réplicas de estadísticas. Quince solicitudes HTTP 200 durante el escalado. |
| Recuperación | Cinco HTTP 500 provocados por la regla controlada; posteriormente diez HTTP 200. |
| Limpieza | Sin contenedores ni volúmenes del clúster temporal; Compose también confirmó su limpieza. |
| Auditoría de entrega | Todos los jobs obligatorios aprobados y evidencias identificadas mediante SHA-256. |

La muestra HTTP final fue 100 % sobre
10 solicitudes; no representa disponibilidad
continua ni un SLA. Los cinco errores provocados se contabilizan por separado.

Las imágenes están disponibles en [usuarios](https://hub.docker.com/r/sebaore13/devops-usuarios/tags)
y [estadísticas](https://hub.docker.com/r/sebaore13/devops-estadisticas/tags).
La etiqueta contiene commit, ejecución e intento. Kubernetes utilizó las
referencias por digest conservadas en el [comprobante de publicación](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/publicacion.json).

El [dashboard HTML de la ejecución](docs/index.html) presenta tiempos,
cobertura, estados de los jobs y muestras HTTP. Se conserva en el repositorio
y en los artefactos de Actions. Los [datos originales](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/metricas-pipeline.json) permiten comprobar
el origen de cada indicador.

La promoción utilizó el entorno protegido **`examen-produccion-simulada`**.
GitHub detuvo el job de Kubernetes hasta recibir la aprobación de **`SebaOre`**,
registrada en el [historial de revisión](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/github-aprobacion.json).
La [configuración conservada](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/github-entorno.json) exige ese revisor y
limita la promoción a `examen-transversal`. El responsable del repositorio puede
iniciar la ejecución y aprobar el entorno; este registro corresponde a esa función.

## CloudWatch y evidencia gráfica

El job de métricas publicó datos en **`DOY0101/Examen`**, región
**`us-east-1`**, y creó el dashboard **`DevOps-Examen-Transversal`**.
Los logs se conservaron en **`/devops/examen/pipeline`**, stream **`48356246581-1`**,
con retención de 14 días. Los [registros de AWS](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch.json)
vinculan la publicación al commit y a la ejecución.

La alarma **`DevOps-Examen-ControlHTTP`** alcanzó **`ALARM`** por los cinco errores
HTTP provocados durante la prueba. La ruta de aplicación se restauró y sus
diez comprobaciones finales fueron correctas. La alarma no envía notificaciones;
su prueba se verifica mediante el estado consultado en AWS.

Los siguientes gráficos fueron exportados directamente mediante
`CloudWatch GetMetricWidgetImage`, con los parámetros y consultas conservados
junto a las imágenes. Corresponden a las muestras del clúster kind ejecutado
en Actions; no representan nodos EKS ni un monitoreo continuo.
Cada serie contiene dos muestras y utiliza el eje temporal en UTC. El
[registro de exportación](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch-graficos.json)
conserva el origen y el SHA-256 de cada imagen.

![CPU de los nodos, en millicores, exportada desde CloudWatch](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch-cpu-nodos.png)

![Memoria de los nodos, en bytes, exportada desde CloudWatch](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch-memoria-nodos.png)

## Evidencias conservadas

| Registro | Contenido |
| --- | --- |
| [Ejecución](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/ejecucion.json) | Commit, rama, tiempos y resultado de los jobs y pasos. |
| [Pruebas](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/pytest.xml) y [cobertura](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/coverage.xml) | Resultados de Pytest ejecutado en el contenedor. |
| [Control de secretos](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/seguridad-secretos.json) | Escaneo del historial y autoprueba. |
| [Quality Gate](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/sonarqube-quality-gate.json) | Respuesta original de SonarQube. |
| [Seguridad de imágenes](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/seguridad-imagenes.json) | Conteos, hallazgos bloqueantes y referencias analizadas; los reportes completos y SBOM están en la misma carpeta. |
| [Aceptación](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/despliegue-simulado.json) | Comprobaciones de aplicación, persistencia y limpieza en Compose. |
| [Kubernetes](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/kubernetes.json) | Estado de nodos, pods, volumen, HPA, endpoints, solicitudes HTTP y limpieza. |
| [Prometheus](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/prometheus-metricas.json) y [Kiali](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/kiali-grafo.json) | Métricas y grafo con 7 nodos y 4 conexiones observadas. |
| [Registro público](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/registro-verificado.json) | Comparación de digests entre Actions y Docker Hub. |
| [CloudWatch](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch.json), [consultas](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch-consultas.json) y [logs](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/cloudwatch-logs.json) | Métricas, alarma y eventos reales de la ejecución. |
| [Aprobación](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/github-aprobacion.json) y [política del entorno](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/github-entorno.json) | Revisión del despliegue y restricción de rama. |
| [Auditoría](docs/evidencias/EXAMEN/2026-12-09/ci-48356246581/auditoria-entrega.json) | Controles obligatorios, estados y hashes de los reportes. |
| [SHA-256](docs/evidencias/EXAMEN/2026-12-09/SHA256SUMS.txt) | Integridad de los archivos conservados. |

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

## Conclusión del equipo

El trabajo nos permitió aprender a trabajar en un entorno colaborativo,
utilizar CI/CD con GitHub Actions y monitorear nuestros sistemas en AWS mediante
CloudWatch. Esta experiencia amplió nuestro conocimiento de las herramientas
disponibles y de su aplicación en futuros proyectos.

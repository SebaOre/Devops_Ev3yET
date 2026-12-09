# Examen transversal: diagnóstico y plan de trabajo

Fecha del diagnóstico: **9 de diciembre de 2026**.
Rama de trabajo: **`examen-transversal`**.
Base: `origin/main`, commit `615963d2cb976d909c3a0738b5e8736f8d125571`.

## Alcance de la entrega

Se prepara la entrega en GitHub del proyecto desarrollado durante el semestre.
Por la modalidad indicada para esta entrega, no se preparan diapositivas ni
presentación oral. Se mantienen los requisitos técnicos del encargo: ramas,
contenedores, pruebas, publicación de imágenes, calidad, seguridad, Kubernetes,
observabilidad, métricas y auditoría.

La revisión utiliza las instrucciones del encargo de las páginas 3 y 4 y la
dimensión «Encargo» de las páginas 6 a 8 de `EFT_DOY0101_Estudiante.pdf`.
Los números de algunos indicadores no coinciden entre el texto y la tabla;
el seguimiento siguiente se organiza por requisito técnico, sin asignar notas
ni redistribuir los porcentajes de la presentación.

## Lo que ya tenemos

- [x] **Rama aislada del examen**, creada desde la versión de `main` que contiene la EP3 y su cierre. No se modifica `main`.
- [x] **Dos microservicios propios** en `services/usuarios/` y `services/estadisticas/`, con la interfaz en `frontend/`.
- [x] **Dockerfiles y Compose**, con comunicación entre servicios, healthchecks, usuario sin privilegios, límites y configuración de persistencia local.
- [x] **Imágenes locales disponibles**: `ep2-usuarios:local` y `ep2-estadisticas:local`. Docker funciona y `docker compose config --quiet` aprobó en esta revisión. La existencia de imágenes no acredita una publicación en Docker Hub.
- [x] **Pruebas de la base ejecutadas nuevamente**: 67 aprobadas, sin fallos ni omisiones, y cobertura combinada de líneas y ramas de 99,60%. La ejecución local utilizó Windows y Python 3.13.7; no sustituye las pruebas de CI en Linux y Python 3.11.
- [x] **Pipeline existente** de pruebas, auditoría de dependencias, SonarQube, construcción de imágenes y despliegue temporal con Compose, con dependencias entre etapas que bloquean la entrega ante fallos.
- [x] **SonarQube y umbral de cobertura**, junto con locks de dependencias y `pip-audit`.
- [x] **Dependabot configurado** y pull requests de actualización existentes. Las actualizaciones automáticas de seguridad de Dependabot no estaban habilitadas al revisar la configuración.
- [x] **Secret scanning y push protection habilitados en GitHub**, comprobados por API. Aún no equivalen a un job de escaneo de secretos dentro del pipeline.
- [x] **Historial real de funcionalidades, hotfix y pull requests**, enlazado en [CONTRIBUTING.md](../CONTRIBUTING.md).
- [x] **Convenciones documentadas**: comparación de Git Flow, GitHub Flow y trunk-based, propósito de ramas y procedimiento para cambios del examen.
- [x] **Manifiestos de Kubernetes y scripts de EKS**, con recursos, probes, réplicas, rutas de Istio y políticas de comunicación.
- [x] **Istio, Kiali, Prometheus y CloudWatch implementados en la EP3**, con once capturas reales y registros de métricas, logs y funcionamiento.
- [x] **Limpieza de la EP3 verificada el 30 de noviembre** y conservada en [sus registros](evidencias/EP3/limpieza/20261130T202647Z/resultado.json). El entorno de esa demostración fue eliminado; sus evidencias son históricas, no un despliegue activo del examen.
- [x] **Activación de Actions para la rama del examen y hotfix** incorporada en los filtros de los workflows. El CI también acepta pull requests hacia `examen-transversal`; se conservan los eventos de `develop` y los pull requests a `main`.
- [x] **Ejecución base del examen aprobada**, commit `1f436ee53b6598742ca114367716c8a691365029`: pruebas y auditorías, SonarQube, construcción y despliegue con Compose. El [run 48327639121](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48327639121) conserva su trazabilidad y el reporte confirma la limpieza del entorno temporal.

## Lo que falta para completar el examen

### Pipeline, imágenes y despliegue

- [ ] Mantener las validaciones aprobadas al incorporar los requisitos restantes y conservar la ejecución final del examen. La ejecución base con Compose ya está aprobada; todavía no incluye publicación en Docker Hub ni despliegue Kubernetes desde CI.
- [ ] Ejecutar las pruebas unitarias y de integración **dentro de un contenedor**. Actualmente `validate` ejecuta PyTest directamente en el runner.
- [ ] Añadir escaneo de las imágenes construidas, además de la auditoría de dependencias, y bloquear la entrega ante hallazgos críticos según una política explícita.
- [ ] Añadir un control reproducible de secretos en CI y conservar su reporte, complementando la protección que ya aplica GitHub.
- [ ] Configurar usuario y credenciales de **Docker Hub** mediante los mecanismos de GitHub, sin incorporarlos al código. La revisión encontró cero secretos y cero variables de Actions configurados en el repositorio.
- [ ] Publicar las imágenes aprobadas en Docker Hub con etiquetas ligadas al commit y conservar sus digests. Las etiquetas locales y las antiguas referencias ECR no acreditan este punto.
- [ ] Incorporar **despliegue automático en Kubernetes** desde el pipeline. El despliegue actual de CI utiliza Compose; los scripts de EKS de la EP3 se ejecutaron por separado.
- [ ] Separar y ejecutar **pruebas de aceptación antes de promover** al entorno de producción simulado. Las verificaciones HTTP actuales de Compose son una base reutilizable.
- [ ] Configurar revisiones y aprobaciones reales para la entrega, sobre la rama y el entorno del examen, sin cambiar la entrega pendiente de `main`.
- [ ] Conservar evidencias de una promoción exitosa y de un bloqueo controlado cuando falla una condición de calidad o seguridad.

### Escalabilidad y observabilidad

- [ ] Integrar autoscaling y balanceo con una demostración verificable desde el pipeline. Estadísticas ya tiene dos réplicas estáticas; todavía no hay un HPA versionado.
- [ ] Mantener usuarios en una sola réplica mientras use SQLite y documentar esa restricción; no escalar horizontalmente una base local como si fuera compartida.
- [ ] Integrar la instalación y comprobación de observabilidad en el flujo del examen, reutilizando Istio, Prometheus, Kiali y CloudWatch. Las pruebas y capturas de la EP3 deben identificarse como antecedentes del semestre.
- [ ] Incorporar un **dashboard del proceso CI/CD** con duración de builds, cobertura, errores y disponibilidad. El dashboard actual de CloudWatch se concentra en infraestructura y logs.
- [ ] Verificar alertas o detección de anomalías y conservar su evidencia, distinguiendo métricas de la malla, métricas de infraestructura y métricas del pipeline.

### Trazabilidad, auditoría y documentación final

- [ ] Aplicar el flujo documentado a los cambios restantes y conservar sus pull requests y revisiones reales. Los PR del semestre ya acreditan una funcionalidad y un hotfix; no se presentan como cambios nuevos del examen.
- [ ] Mapear los controles de seguridad y auditoría a referencias técnicas concretas, con scripts, reportes y criterios de bloqueo. No declarar certificaciones ni cumplimiento legal que no se haya evaluado.
- [ ] Consolidar el README final del examen con arquitectura, flujo de ramas, etapas del pipeline, ejecución local y evidencias enlazadas por commit.
- [ ] Añadir decisiones, conclusiones y aportes de cada integrante a partir del trabajo efectivamente realizado; no inventar intervenciones o revisiones.
- [ ] Comprobar enlaces, ausencia de credenciales, correspondencia entre imágenes y código, y limpieza de los entornos temporales utilizados para las nuevas demostraciones.

## Orden de implementación

1. Obtener una ejecución base del examen y cerrar las convenciones de colaboración: **completado**.
2. Añadir pruebas en contenedor y controles de imágenes y secretos.
3. Configurar y verificar la publicación en Docker Hub.
4. Incorporar Kubernetes, aceptación previa y promoción con aprobación.
5. Demostrar escalabilidad, observabilidad y métricas del pipeline.
6. Consolidar evidencias, auditoría y README final del examen.

La publicación en Docker Hub requiere una cuenta y credenciales del registro.
Las aprobaciones requieren participación real de otro integrante. Un entorno AWS
nuevo, si se utiliza para las nuevas evidencias, necesita una sesión vigente del
Learner Lab; no se reutilizan como vigentes las credenciales temporales de la EP3.

## Evidencias del diagnóstico

### Primera ejecución de Actions

El commit `f4606f335b59c13b10a2c2be075a805c41920e21` generó estas ejecuciones:

- [Validación de manifiestos: aprobada](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48326791550).
- [CI principal: bloqueado por la auditoría](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48326791536).

En el CI principal aprobaron la instalación, la sintaxis y las pruebas. La
auditoría de herramientas encontró hallazgos en `filelock 4.2.4`; las auditorías
de los locks de usuarios y estadísticas no registraron vulnerabilidades en esa
ejecución. SonarQube, construcción y despliegue quedaron bloqueados por sus
dependencias de calidad. Este resultado demuestra un bloqueo real y se conserva,
sin presentarlo como una ejecución completa aprobada.

Se actualizó la dependencia de herramientas a `filelock 4.3.0`, con wheel y hash
verificados contra los [metadatos de PyPI](https://pypi.org/project/filelock/4.3.0/).
La [nueva ejecución 48327639121](https://github.com/SebaOre/Devops_Ev-2/actions/runs/48327639121)
aprobó las cuatro etapas del pipeline en el commit `1f436ee53b6598742ca114367716c8a691365029`.
La comprobación independiente en un contenedor Linux/Python 3.11 también aprobó
la instalación con hashes, `pip check` y la auditoría del entorno.

Los [reportes originales del CI aprobado](evidencias/EXAMEN/2026-12-09/ci-base-aprobado/)
incluyen JUnit, cobertura, auditorías, Quality Gate y comprobaciones HTTP del
despliegue. El resultado de Compose acredita frontend, salud, CRUD, comunicación
entre servicios, persistencia al recrear usuarios y limpieza de sus contenedores,
red y volumen temporales. Es evidencia de la base heredada del semestre; no
acredita por sí sola los requisitos del examen que continúan pendientes arriba.

La carpeta [evidencias/EXAMEN/2026-12-09](evidencias/EXAMEN/2026-12-09/) conserva
el inventario de configuración de GitHub, los reportes JUnit y de cobertura
de esta revisión y las comprobaciones locales. El inventario contiene nombres y
estados de configuración, no valores de credenciales.

Las pruebas locales presentaron dos avisos de deprecación: TestClient/HTTPX y
`declarative_base` de SQLAlchemy. No produjeron fallos, pero deben revisarse al
actualizar dependencias. El fallo reciente de CI en una rama de Dependabot no
se atribuye a la base del examen sin revisar la ejecución de su propio commit.

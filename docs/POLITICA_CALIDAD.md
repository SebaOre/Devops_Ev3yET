# Política de calidad, seguridad y entrega

El pipeline aplica condiciones de aprobación antes de construir, publicar o
promover una imagen. Un error de herramienta o un reporte ausente no equivale
a una aprobación.

## Condiciones de bloqueo

| Control | Criterio | Evidencia |
| --- | --- | --- |
| Pruebas | Suite en contenedor aprobada; cobertura combinada de servicios de al menos 90%. | JUnit y `coverage.xml`. |
| Dependencias | `pip-audit --strict` sin vulnerabilidades conocidas en los locks de ambos servicios y el entorno de herramientas. | Tres reportes de auditoría. |
| Secretos | Historial Git sin hallazgos; el detector debe rechazar un canario sintético transitorio. | Reporte Gitleaks redactado y resultado de autoprueba. |
| Código | Quality Gate de SonarQube: seguridad A y cobertura mínima de 90%. | Respuesta del Quality Gate y resultado del escáner. |
| Imágenes | Toda vulnerabilidad crítica bloquea; una vulnerabilidad alta bloquea si tiene versión corregida. Los hallazgos restantes se conservan visibles. | Trivy, resumen de política y SBOM CycloneDX de aplicaciones y proxy. |
| Procedencia | Commit, checkout limpio, identidad OCI y SHA-256 del paquete deben coincidir. | Manifiesto de imágenes y verificador de artefactos. |
| Aceptación | Frontend, salud, CRUD, comunicación y persistencia deben aprobar antes de la promoción. | Reporte del entorno Compose temporal. |
| Kubernetes | Rollout, malla, escalado, observabilidad y restauración tras fallo controlado deben aprobar. | Reportes de Kubernetes, Kiali y Prometheus. |
| Limpieza | No deben quedar contenedores ni volúmenes propios de las simulaciones. | Resultado de limpieza de cada entorno. |

Los canarios y las cargas controladas se identifican como pruebas. Sus resultados
no se presentan como incidentes espontáneos, benchmarks ni métricas de producción
continua. Las métricas HTTP finales se calculan sobre sus muestras observadas.

Las excepciones de [Gitleaks](../.gitleaks.toml) se limitan a valores y rutas
exactos: la huella pública de firma utilizada por la
[imagen oficial de Python](https://github.com/docker-library/python/blob/master/3.11/slim-trixie/Dockerfile)
y el SHA-256 comprobado de un reporte de auditoría. Se mantienen las reglas
predeterminadas y la autoprueba de rechazo del canario.

## Integridad y acceso

Las dependencias se instalan con hashes y wheels. Los binarios externos y los
manifiestos descargados tienen versiones y SHA-256 en
[`herramientas.json`](../devops/herramientas.json). Las imágenes publicadas se
referencian por digest; la etiqueta incluye commit, ejecución e intento.

Los jobs tienen permisos de lectura por defecto y no conservan credenciales de
checkout. Las credenciales de registro y AWS se proporcionan como secretos de
Actions; no están en imágenes, manifiestos ni reportes. La publicación y el uso
de AWS no se ejecutan con código de pull requests.

La promoción utiliza el entorno `examen-produccion-simulada`; las comprobaciones
anteriores se ejecutan en `examen-pruebas`. La configuración efectiva de revisores
y reglas se conserva con las evidencias de GitHub de la entrega.

## Correspondencia con prácticas SSDF

Se utiliza NIST SP 800-218, SSDF v1.1, como referencia técnica para relacionar
controles con evidencias del ciclo de desarrollo. No se afirma una certificación.

| Práctica de referencia | Aplicación en el proyecto |
| --- | --- |
| PO.3, herramientas de soporte | Herramientas versionadas y descargas verificadas en CI. |
| PO.4, criterios de comprobación | Umbral de cobertura y bloqueos de seguridad declarados y automatizados. |
| PS.2, verificación de integridad | Checksums del paquete y digests de imágenes vinculados al commit. |
| PS.3, conservación de entregas | Código, imágenes y reportes trazables; evidencias seleccionadas versionadas. |
| PW.7, revisión y análisis de código | SonarQube y revisión mediante pull requests. |
| PW.8, pruebas del código ejecutable | Pruebas en contenedor, aceptación y comprobaciones Kubernetes. |
| RV.1, identificación de vulnerabilidades | Auditorías de dependencias, escaneo de imágenes y actualizaciones de Dependabot. |

Referencias: [NIST SSDF](https://csrc.nist.gov/Projects/SSDF),
[mapeo SSDF a DevSecOps](https://pages.nist.gov/nccoe-devsecops/mapping-ssdf.html),
[Trivy](https://trivy.dev/docs/latest/configuration/others/),
[Gitleaks](https://github.com/gitleaks/gitleaks) y
[entornos de GitHub](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

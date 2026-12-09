# Convenciones de colaboración

## Ramas y alcance del examen

El semestre utiliza un flujo con `main`, `develop` y ramas temporales
`feature/<cambio>` y `hotfix/<correccion>`. Para preparar el examen sin alterar
la evaluación pendiente de corrección, se creó `examen-transversal` desde
`origin/main`, commit `615963d2cb976d909c3a0738b5e8736f8d125571`.

| Rama | Propósito y destino de cambios nuevos |
| --- | --- |
| `main` | Entrega del semestre que contiene la EP3. Se conserva sin cambios durante la preparación del examen. |
| `develop` | Integración histórica del semestre. No recibe el trabajo nuevo del examen. |
| `examen-transversal` | Integración y entrega del examen mientras `main` permanece reservada. |
| `feature/examen-<cambio>` | Nueva funcionalidad del examen; pull request hacia `examen-transversal`. |
| `hotfix/examen-<correccion>` | Corrección acotada del examen; pull request hacia `examen-transversal`. |

El aislamiento del examen es una adaptación temporal del flujo del semestre,
no una implementación completa de Git Flow. No se cambian las ramas de destino
de los pull requests históricos.

## Comparación de estrategias

| Estrategia | Aplicación y ventaja | Relación con este proyecto |
| --- | --- | --- |
| Git Flow | Separa integración, versiones y correcciones; resulta útil cuando se mantienen entregas distintas en paralelo. | El semestre ya tiene `develop`, `main`, funcionalidades y hotfix. La rama del examen permite preparar otra entrega sin modificar la EP3. No se exige crear ramas `release/` que no se han utilizado. |
| GitHub Flow | Ramas breves y pull requests hacia una rama principal desplegable; reduce la coordinación cuando se publica continuamente. | Se reutiliza la revisión mediante pull requests, pero el trabajo del examen se integra en su propia rama mientras `main` está reservada. |
| Trunk-based development | Integraciones pequeñas y frecuentes en una rama principal; requiere pruebas rápidas y cambios que puedan integrarse continuamente. | No se adopta para esta preparación porque el requisito actual es mantener `main` sin modificaciones hasta la corrección de la EP3. |

## Secuencia para un cambio del examen

```bash
git fetch origin
git switch examen-transversal
git pull --ff-only origin examen-transversal
git switch -c feature/examen-descripcion-del-cambio
# Implementar y ejecutar las comprobaciones pertinentes.
git add <archivos-del-cambio>
git commit -m "feat(examen): describe el comportamiento incorporado"
git push -u origin feature/examen-descripcion-del-cambio
```

El pull request debe tener como base `examen-transversal`. Una corrección usa
el mismo flujo con `hotfix/examen-<correccion>`. No se integra el examen a
`main` ni se realizan force pushes.

## Commits y pull requests

- Redactar los commits en español y separar cambios que puedan revisarse de forma independiente.
- Usar tipos como `feat`, `fix`, `test`, `ci` y `docs`, seguidos del alcance y una descripción concreta.
- Explicar en el cuerpo el problema, el cambio y las comprobaciones cuando el título no sea suficiente.
- Describir en el pull request el resultado, los archivos relevantes y la validación realizada.
- Relacionar el pull request con la ejecución de Actions y con el commit utilizado para construir las imágenes.
- Solicitar una revisión real de otro integrante; no registrar aprobaciones que no hayan ocurrido.
- Mantener credenciales, bases locales, entornos y resultados temporales fuera de Git.

Estas convenciones describen el procedimiento del equipo. La configuración de
revisiones obligatorias y entornos protegidos es un pendiente identificado en
el diagnóstico del examen; no se afirma que esté aplicada por documentarla.

## Antecedentes verificables del semestre

- [Funcionalidad mediante PR #2](https://github.com/SebaOre/Devops_Ev-2/pull/2): `feature/tercer-cambio` hacia `develop`.
- [Hotfix mediante PR #3](https://github.com/SebaOre/Devops_Ev-2/pull/3): `hotfix/correccion-health` hacia `main`.
- [Sincronización del hotfix, PR #4](https://github.com/SebaOre/Devops_Ev-2/pull/4): `main` hacia `develop`.
- [Pipeline y microservicios, PR #7](https://github.com/SebaOre/Devops_Ev-2/pull/7).
- [Cierre de la EP3, PR #21](https://github.com/SebaOre/Devops_Ev-2/pull/21).

Estos enlaces acreditan trabajo anterior. Los cambios nuevos y sus revisiones
se documentarán con los pull requests y ejecuciones propios del examen.

# Estrategia de ramas y colaboración

## Flujo del proyecto

El semestre utiliza `main`, `develop` y ramas de funcionalidad y hotfix. El examen
se integra en `examen-transversal`, creada desde el commit
`615963d2cb976d909c3a0738b5e8736f8d125571` de `main`. Esta separación conserva
la EP3 entregada mientras se prepara y evalúa una entrega distinta.

| Rama | Función |
| --- | --- |
| `main` | Entrega de EP3, conservada sin los cambios del examen. |
| `develop` | Integración del trabajo previo del semestre. |
| `examen-transversal` | Integración y entrega del examen. |
| `feature/<cambio>` | Desarrollo de funcionalidades con pull request a la rama de integración correspondiente. |
| `hotfix/<correccion>` | Corrección acotada y trazable mediante pull request. |

El pipeline comprueba push a `develop` y pull requests a `main`, además de las
ramas y pull requests del examen. La simulación exige los controles técnicos
antes de aprobar una entrega; la revisión humana se acredita por los registros
de GitHub, no por la sola existencia de esta convención.

## Comparación de estrategias

| Estrategia | Ventaja y aplicación en el proyecto |
| --- | --- |
| Git Flow | Separa integración, versiones y hotfix; permite mantener entregas paralelas. El semestre utiliza parte de esta estructura, sin afirmar un ciclo completo de ramas `release/`. |
| GitHub Flow | Ramas breves y pull requests a una rama desplegable. Se adopta la revisión de cambios, con una rama de entrega separada para preservar la EP3. |
| Trunk-based development | Integración frecuente en una rama principal y pruebas rápidas. No se adopta durante el examen porque `main` debe conservar la entrega anterior. |

## Convenciones

Los commits usan español y tipos `feat`, `fix`, `test`, `ci` y `docs` con una
descripción concreta. Cada pull request identifica el cambio, sus comprobaciones
y la ejecución de Actions; las revisiones se realizan por los integrantes.
Las funcionalidades y correcciones se mantienen acotadas. No se reescribe la
historia compartida ni se incorporan credenciales o resultados temporales.

## Pull requests del semestre

| Registro | Flujo acreditado |
| --- | --- |
| [PR #2](https://github.com/SebaOre/Devops_Ev-2/pull/2) | `feature/tercer-cambio` hacia `develop`. |
| [PR #3](https://github.com/SebaOre/Devops_Ev-2/pull/3) | `hotfix/correccion-health` hacia `main`. |
| [PR #4](https://github.com/SebaOre/Devops_Ev-2/pull/4) | Sincronización del hotfix de `main` hacia `develop`. |
| [PR #7](https://github.com/SebaOre/Devops_Ev-2/pull/7) | Pipeline y microservicios de la EP2. |
| [PR #21](https://github.com/SebaOre/Devops_Ev-2/pull/21) | Cierre y evidencias de la EP3. |

Estos registros corresponden al semestre; no se presentan como revisiones del
código nuevo del examen. Los resultados del examen se vinculan a su propio
commit y ejecución.

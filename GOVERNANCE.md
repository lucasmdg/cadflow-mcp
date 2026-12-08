# Gobernanza del Proyecto

## Roles

| Rol | Responsabilidad |
| :--- | :--- |
| **Mantenedor principal** (`@lucasmdg`) | Visión, releases, decisiones finales de arquitectura |
| **Mantenedores de área** | Revisión de PR por dominio: núcleo, BIM, GIS, UI, docencia |
| **Colaboradores** | PRs, rulepacks, presets, workflows, traducciones |
| **Comunidad** | Issues, discusiones, pruebas en entornos reales |

## Toma de decisiones

1. Cambios menores: 1 aprobación de mantenedor + CI en verde.
2. Cambios de contrato (`BaseCADBackend`, `CadOp`, esquema de workflows): ADR en `docs/adr/` + 2 aprobaciones.
3. Cambio de nivel de verificación a `verified`: requiere evidencia reproducible (log real, versión del software, comando) en el PR.

## Reglas de calidad innegociables

- Cero `TODO`, `NotImplementedError` o mocks en `src/`.
- `ruff check .`, `mypy src` y `pytest` en verde.
- Toda imagen de `docs/assets/` generada por `scripts/generate_readme_assets.py`.
- Aviso de responsabilidad profesional en informes, UI y README.

## Versionado

[SemVer 2.0](https://semver.org/lang/es/). Cambios registrados en `CHANGELOG.md`
siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

# Instrucciones para agentes

Repo de ARCONTE Skills Manager: una skill (`skills/arconte-skills-manager/`) con un script en Python, solo con biblioteca estándar, que centraliza las skills de Claude Code, Codex, OpenCode y Antigravity y genera un catálogo.

## Mapa

| Ruta | Contenido |
|---|---|
| `skills/arconte-skills-manager/scripts/skills_manager.py` | Todo el código |
| `skills/arconte-skills-manager/defaults/` | Categorías, tags y descripciones de MCP genéricas |
| `tests/test_skills_manager.py` | Tests sobre un `HOME` temporal (`ASM_HOME`) |
| `tools/security_audit.py` | Auditoría previa a publicar |
| `tools/hooks/pre-commit` | Hook que ejecuta la auditoría y gitleaks |
| `docs/METODO.md` | Diseño y método replicable |

## Comandos

- Tests: `python -m unittest discover -s tests -v`
- Auditoría: `python tools/security_audit.py`

## Reglas

1. Ejecuta los tests y la auditoría antes de dar un cambio por terminado.
2. No escribas en el repo rutas de la máquina, nombres, correos, tokens ni configuración personal. Eso va en `~/.agents/skills-manager/config.json`.
3. No ejecutes `setup`, `centralize`, `refresh` ni `all` contra el `HOME` real para probar: usa los tests, que fijan `ASM_HOME` en una carpeta temporal.
4. Lo que mueva o enlace carpetas del usuario debe hacer backup y tener un test.
5. `refresh` no puede usar la red.
6. No añadas dependencias.

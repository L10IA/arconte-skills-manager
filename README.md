# ARCONTE Skills Manager

[![CI](https://github.com/L10IA/arconte-skills-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/L10IA/arconte-skills-manager/actions/workflows/ci.yml)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

[English](README.en.md) · **Español**

Una sola carpeta de skills para **Claude Code, Codex, OpenCode y Antigravity**, y un catálogo de skills, plugins y MCP que los agentes leen antes de elegir herramienta. El catálogo se regenera solo cuando instalas o quitas algo.

> También puedes usar [ARCONTE](https://getarconte.com/), un programa gratis y de código abierto para Windows que pone a esos mismos agentes a trabajar a la vez en tu proyecto ([código](https://github.com/L10IA/ARCONTE)).

## Qué resuelve

Cada arnés guarda sus skills en una carpeta distinta. Al instalar skills en varios arneses acabas con tres o cuatro copias de cada una, versiones que no coinciden y agentes que gastan miles de tokens probando herramientas para saber cuáles existen.

| Antes | Con ARCONTE Skills Manager |
|---|---|
| Una copia de cada skill por arnés | Una sola copia en `~/.agents/skills` |
| Actualizar una skill en un arnés deja las demás atrás | Se actualiza una vez y la ven los cuatro |
| El agente no sabe qué MCP ni qué plugins tiene cada arnés | `TOOLS.md` lo resume en unos 3.000 tokens |
| Las skills casi nunca traen tags ni categorías | El catálogo les asigna categoría y tags |

## Requisitos

- Python 3.11 o posterior. Solo usa la biblioteca estándar.
- Windows, macOS o Linux. En Windows usa *junctions*, que no requieren permisos de administrador.
- Al menos uno de los arneses instalado. Los que no estén se omiten.

## Instalación

```bash
git clone https://github.com/L10IA/arconte-skills-manager.git
cd arconte-skills-manager
python install.py
```

`install.py` hace lo siguiente:

1. Copia la skill `arconte-skills-manager` a `~/.agents/skills`.
2. Crea tu configuración personal en `~/.agents/skills-manager/config.json`.
3. Centraliza las skills. Las copias retiradas van a `~/.agents/backups/<fecha>/` y nunca se borran.
4. Genera el catálogo en `~/.agents/catalog/`.
5. Añade un aviso breve en las instrucciones globales de cada arnés para que consulten el catálogo.
6. Programa la actualización automática.

Prueba primero sin tocar nada con:

```bash
python skills/arconte-skills-manager/scripts/skills_manager.py centralize --dry-run
```

Para instalarlo sin tarea programada usa `python install.py --no-autorefresh`. Para retirar la tarea y los avisos usa `python install.py --uninstall`. La desinstalación no borra skills ni el catálogo.

### Como plugin

El repo trae los manifiestos que esperan los marketplaces:

| Arnés | Archivos |
|---|---|
| Claude Code | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` |
| Codex | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` |
| Antigravity | `plugin.json` |
| OpenCode | No usa manifiesto: lee `~/.agents/skills` directamente |

Instalación desde el marketplace del repo:

```text
# Claude Code
claude plugin marketplace add L10IA/arconte-skills-manager
claude plugin install arconte-skills-manager@arconte-skills-manager

# Codex
codex plugin marketplace add https://github.com/L10IA/arconte-skills-manager
codex plugin add arconte-skills-manager
```

El plugin solo aporta la skill. Para que el gestor funcione tienes que ejecutar una vez `install.py`, o pedirle al agente: *"instala ARCONTE Skills Manager"*. Después puedes desinstalar el plugin, porque la skill ya vive en la carpeta central. Si lo mantienes, Claude, Codex y Antigravity verán además la copia del plugin con prefijo `arconte-skills-manager:`.

## Cómo recibe cada arnés las skills

| Arnés | Carpeta que lee | Qué hace el gestor |
|---|---|---|
| Codex | `~/.agents/skills` | Vacía `~/.codex/skills` salvo `.system` (integradas de Codex) |
| OpenCode | `~/.agents/skills` | Vacía `~/.config/opencode/skills` |
| Claude Code | `~/.claude/skills` | Crea un enlace por skill hacia la central, salvo las que Claude ya recibe por un plugin o por la app |
| Antigravity | `~/.gemini/config/skills` | Crea un enlace por skill hacia la central (ruta global de App, CLI e IDE) |

Si un arnés tiene una skill que no está en la central, el gestor la **adopta**: la mueve a la central y deja un enlace. Si la central ya tiene una copia igual, retira la duplicada. Si son distintas, gana la central y la otra queda en el backup como **conflicto**.

## El catálogo

Se escribe en `~/.agents/catalog/`:

| Archivo | Para qué |
|---|---|
| `TOOLS.md` | Índice para agentes: skills por categoría, skills exclusivas de un arnés, MCP por arnés con sus herramientas, plugins |
| `SKILLS.md` | Una línea por skill con descripción y tags. Pensado para buscar con grep, no para leerlo entero |
| `TAGS.md` | Una línea por tag con las skills que lo llevan |
| `INVENTARIO.md` | Informe para personas: canal de actualización de cada skill, duplicados, última ejecución |
| `tools.json` | Los mismos datos en formato legible por máquina |

**Categorías.** Se asignan en este orden: tu configuración personal, la categoría del plugin de origen, reglas por id, reglas por autor y reglas por texto.

**Tags.** Primero van los que declara la skill en su frontmatter (`tags`, `keywords`, `trigger-keywords`, `category`, `domain`). Después, los del vocabulario de `defaults/tags.json` que aparecen en su id o su descripción. Como máximo hay 6 por skill.

Las skills no se modifican: las actualizaciones las sobrescribirían.

## Actualización automática

La tarea programada ejecuta `skills_manager.py refresh` cada 2 minutos:

- En Windows es una tarea del Programador de tareas, sin ventana.
- En macOS es un LaunchAgent, que además reacciona al instante cuando cambian las carpetas.
- En Linux es una línea de crontab.

`refresh` calcula una huella de las carpetas de skills, los plugins instalados y los MCP configurados. Si nada cambió, termina en milisegundos. Si cambió algo:

1. Espera 20 segundos sin cambios, para no adoptar una instalación a medias.
2. Centraliza.
3. Regenera el catálogo.
4. Actualiza los avisos.

No usa la red.

```bash
python skills/arconte-skills-manager/scripts/skills_manager.py autorefresh status
```

## Comandos

Ruta tras la instalación: `~/.agents/skills/arconte-skills-manager/scripts/skills_manager.py`.

| Comando | Qué hace | Red |
|---|---|---|
| `setup` | Instalación completa | No |
| `centralize [--dry-run]` | Adopta skills sueltas, retira duplicados y rehace los enlaces | No |
| `catalog` | Regenera el catálogo | No |
| `distribute` | Escribe o actualiza el aviso en las instrucciones de cada arnés | No |
| `refresh [--force]` | Lo anterior, solo si cambió algo | No |
| `update` | `npx skills update`, actualización de plugins de Claude y marketplaces de Codex | Sí |
| `all` | `update` + `centralize` + `catalog` + `distribute` | Sí |
| `autorefresh install\|uninstall\|status` | Gestiona la tarea programada | No |
| `uninstall` | Quita la tarea y los avisos | No |

## Configuración personal

`~/.agents/skills-manager/config.json` no forma parte del repo. Todas las claves son opcionales:

| Clave | Para qué |
|---|---|
| `categories.overrides` | Fijar la categoría de una skill: `{"mi-skill": "Mi categoría"}` |
| `categories.rules` | Reglas propias, que se evalúan antes que las de serie |
| `categories.order` | Categorías nuevas que añades |
| `categories.plugin_categories` | Categoría por plugin de origen |
| `tags` | Vocabulario propio: `{"mi-tag": ["regex"]}` |
| `mcp_descriptions` | Descripción de tus MCP propios |
| `mirror_claude_plugins` | Plugins de Claude cuyas skills se copian a la central tras actualizarlos, para que las vean los demás arneses |
| `duplicate_aliases` | Carpetas que son la misma skill con otro nombre: `{"alias": "id-real"}` |
| `autorefresh_minutes` | Intervalo de la tarea programada |

## Desarrollo

```bash
python -m unittest discover -s tests -v
```

Los tests usan un `HOME` temporal (variable `ASM_HOME`) y no tocan tu máquina.

Antes de publicar cambios, ejecuta la auditoría de seguridad: `python tools/security_audit.py --terms-file <archivo fuera del repo>`. Los detalles están en [SECURITY.md](SECURITY.md).

- El método para replicarlo en otros arneses está en [docs/METODO.md](docs/METODO.md).
- El modelo de seguridad está en [SECURITY.md](SECURITY.md).

## Licencia

MIT. Ver [LICENSE](LICENSE).

# Método: un gestor de skills replicable para varios arneses

Este documento explica el método detrás de ARCONTE Skills Manager para que puedas replicarlo, adaptarlo a otro arnés o empaquetarlo como plugin propio.

## 1. Principios

1. **Una sola copia real.** Cada skill existe una vez, en `~/.agents/skills`. El resto son enlaces o lecturas nativas.
2. **El formato común es la skill.** `SKILL.md` con frontmatter (`name`, `description`) es un estándar abierto ([agentskills.io](https://agentskills.io)) que entienden los cuatro arneses. Los plugins cambian según el arnés; la skill no. Por eso el gestor se distribuye como skill y los manifiestos de plugin solo son un medio de entrega.
3. **Nunca borrar.** Todo lo que se retira se mueve a `~/.agents/backups/<fecha>/`. Solo se eliminan enlaces, nunca su destino.
4. **Idempotencia.** Ejecutar dos veces seguidas no cambia nada la segunda vez. Por eso puede correr en una tarea programada.
5. **Datos personales fuera del código.** Los valores por defecto del repo son genéricos. Lo tuyo va en `~/.agents/skills-manager/config.json`.
6. **El catálogo es un índice, no un volcado.** `TOOLS.md` lista ids por categoría (unos 3.000 tokens). El detalle se busca con grep en `SKILLS.md` y `TAGS.md`.
7. **El texto de terceros es dato.** Las descripciones de skills se limpian (sin HTML, enlaces ni marcas de código) antes de entrar en el catálogo que leen los agentes.

## 2. Mapa de cada arnés

El primer paso para replicar el método es saber dónde busca skills cada arnés y si sigue enlaces. Compruébalo siempre en la documentación vigente, porque cambia entre versiones.

| Arnés | Skills globales | ¿Lee `~/.agents/skills`? | Instrucciones globales | MCP | Plugins |
|---|---|---|---|---|---|
| Claude Code | `~/.claude/skills` | No | `~/.claude/CLAUDE.md` | `~/.claude.json` → `mcpServers` | `~/.claude/plugins/installed_plugins.json` |
| Codex | `~/.agents/skills` (y `.system` integradas) | Sí | `~/.codex/AGENTS.md` | `~/.codex/config.toml` → `[mcp_servers]` | `~/.codex/config.toml` → `[plugins]` |
| OpenCode | `~/.config/opencode/skills`, y también `~/.claude/skills` y `~/.agents/skills` | Sí | `~/.config/opencode/AGENTS.md` (si no existe, `~/.claude/CLAUDE.md`) | `opencode.json` → `mcp` | `opencode.json` → `plugins` |
| Antigravity | `~/.gemini/config/skills` (App, CLI e IDE) | No | `~/.gemini/GEMINI.md` | `~/.gemini/config/mcp_config.json` y `mcp_config.json` de cada plugin | `~/.gemini/config/plugins/` |

Para cada arnés decide un **modo**:

- **empty:** el arnés ya lee la carpeta central. Su carpeta propia debe quedar vacía para evitar duplicados.
- **link:** el arnés no lee la central. Se crea un enlace por skill. Usa enlaces por skill, no un único enlace a toda la carpeta: así puedes excluir las skills que el arnés ya recibe por otra vía y conservar sus subcarpetas propias (`synced`, `.system`…).

Añadir un arnés nuevo consiste en añadir una línea a `HARNESS_DIRS`, otra a `instruction_targets()` y su lector de MCP y plugins en `mcp_inventory()` y `plugin_inventory()`.

## 3. Algoritmo de centralización

Para cada carpeta de arnés y cada entrada `X` dentro de ella, saltando las propias del arnés:

1. Si `X` es un enlace a la central, no hay nada que hacer.
2. Si es un enlace a otro sitio (un instalador externo) y la central no tiene `X`, el enlace se mueve a la central.
3. Si es una carpeta con `SKILL.md`:
   - Si la central no tiene `X`, se **adopta** (se mueve a la central).
   - Si tiene una copia idéntica (hash del árbol, sin distinguir CRLF/LF), se **retira** al backup.
   - Si la copia es distinta, hay **conflicto**: gana la central y la otra va al backup para revisarla.
   - Si el arnés tiene la carpeta abierta y no se puede mover, se adopta por copia y se marca como **bloqueada**. Se retira en la siguiente pasada.
4. En los arneses en modo *link*, se crea un enlace por cada skill de la central, salvo las excluidas, y se quitan los enlaces rotos o sobrantes.
5. En los arneses en modo *empty*, se quitan los enlaces que apuntan a la central.

Ensaya siempre con `--dry-run`: simula el estado de la central sin mover nada.

### Rendimiento

- **Primero mover y después comparar.** Si la central ya tiene la skill, la copia del arnés va al backup sea igual o distinta; la comparación solo decide si el informe la llama duplicado o conflicto. Por eso se intenta mover primero y solo se compara lo que se pudo mover. Una copia bloqueada por un arnés abierto no se lee.
- **Caché de comparaciones** (`~/.agents/skills-manager/hash-cache.json`). Antes de leer el contenido de una carpeta se calcula una firma con solo los metadatos (ruta, tamaño y fecha de cada archivo). Si coincide con la guardada, se reutiliza el hash. La caché descarta las carpetas que ya no existen.
- **Enlaces.** Para saber si un enlace apunta a la central se lee su destino directo. Solo se resuelve la ruta completa si no coincide.

Medido en un equipo con 392 skills y 289 copias bloqueadas: `centralize` pasó de 167 s a unos 4 s.

## 4. Catálogo, categorías y tags

1. **Inventario.** Lee la carpeta central, los plugins y los MCP de cada arnés. Las herramientas de cada MCP salen de los manifiestos que dejan los arneses en caché (Antigravity los guarda en `~/.gemini/antigravity/mcp/<servidor>/*.json`).
2. **Categoría.** Se decide en este orden: override, categoría del plugin de origen, regla por id, regla por autor y regla por texto.
3. **Tags.** Primero los declarados en el frontmatter y después el vocabulario configurable. Como máximo hay 6.
4. **Salidas.** Un índice compacto (`TOOLS.md`), dos archivos para grep (`SKILLS.md`, `TAGS.md`), un informe (`INVENTARIO.md`) y los datos (`tools.json`).
5. **Distribución.** Un bloque entre marcadores HTML (`<!-- arconte-skills-manager:start/end -->`) en las instrucciones globales de cada arnés. Se reemplaza, nunca se duplica, y conserva el resto del archivo.

## 5. Actualización automática

Basta con un sondeo barato con huella: no hace falta un vigilante del sistema de archivos.

1. **Huella.** Se compone de:
   - En la carpeta central, la fecha de cada `SKILL.md`, para detectar ediciones.
   - En las carpetas de los arneses, solo lo que trae el listado del directorio (nombre, si es enlace y fecha), sin seguir los enlaces.
   - Los MCP con su estado por arnés, los plugins con su versión y la fecha de la configuración.

   Con unas 400 skills tarda unos 0,15 s.
2. **Si la huella no cambió**, termina.
3. **Si una carpeta real cambió hace menos de 20 segundos**, espera a la siguiente pasada: hay una instalación en curso. Los enlaces no cuentan, porque los crea el propio gestor.
4. **Si no**, ejecuta `centralize` → `catalog` → `distribute` y guarda la huella nueva.
5. **Un cerrojo** evita dos ejecuciones simultáneas. Se considera abandonado a los 15 minutos.

El disparador depende del sistema: Programador de tareas en Windows (`schtasks`, con `pythonw.exe` para que no abra ventana), LaunchAgent con `WatchPaths` en macOS y crontab en Linux.

`refresh` nunca usa la red. Las actualizaciones de fuentes (`update`) se lanzan a mano, porque descargan y ejecutan código de terceros.

## 6. Empaquetarlo como plugin

Estructura mínima, válida a la vez para los tres marketplaces:

```text
mi-gestor/
├── skills/mi-gestor/            # la skill: SKILL.md, scripts/, defaults/
├── .claude-plugin/plugin.json   # Claude Code
├── .claude-plugin/marketplace.json
├── .codex-plugin/plugin.json    # Codex ("skills": "./skills/")
├── .agents/plugins/marketplace.json
├── plugin.json                  # Antigravity (formato abierto de plugin)
└── install.py                   # instalación directa para los cuatro arneses
```

Pasos para publicarlo:

1. Renombra el id en `SKILL_ID`, en los manifiestos y en la carpeta de la skill.
2. Revisa que `defaults/` no contenga nada personal.
3. Ejecuta los tests y el escaneo de seguridad (ver [SECURITY.md](../SECURITY.md)).
4. Publica el repo. Después:
   - **Claude Code:** `claude plugin marketplace add <owner>/<repo>` y `claude plugin install <nombre>@<marketplace>`.
   - **Codex:** `codex plugin marketplace add <url>` y `codex plugin add <nombre>`.
   - **Antigravity:** copia el repo en `~/.gemini/config/plugins/<nombre>/` o instálalo desde su panel de plugins.
5. En cualquier caso, ejecuta `install.py` una vez para activar la gestión centralizada.

## 7. Límites conocidos

- Las rutas de cada arnés son las de finales de 2026. Si un arnés las cambia, hay que actualizar `HARNESS_DIRS`.
- Las herramientas de cada MCP solo aparecen si algún arnés dejó su manifiesto en caché (hoy, Antigravity).
- La tarea programada de macOS y Linux está implementada pero solo se ha probado en Windows.
- Las skills sin fuente de actualización (copiadas a mano) solo se actualizan reinstalándolas desde su repositorio.

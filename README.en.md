# ARCONTE Skills Manager

[![CI](https://github.com/L10IA/arconte-skills-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/L10IA/arconte-skills-manager/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

**English** · [Español](README.md)

One skills folder for **Claude Code, Codex, OpenCode and Antigravity**, plus a catalog of skills, plugins and MCP servers that agents read before picking a tool. The catalog regenerates itself whenever you install or remove something.

> You can also use [ARCONTE](https://getarconte.com/en/), a free, open-source Windows app that puts those same agents to work on your project at the same time ([code](https://github.com/L10IA/ARCONTE)).

> The tool's messages, the generated catalog and the detailed docs (`docs/METODO.md`, `SECURITY.md`) are in Spanish. The code is plain Python, so translating them is straightforward; contributions are welcome.

## The problem

Every harness keeps its skills in a different folder. Install skills in several harnesses and you end up with three or four copies of each, mismatched versions, and agents spending thousands of tokens probing tools just to learn what exists.

| Before | With ARCONTE Skills Manager |
|---|---|
| One copy of every skill per harness | A single copy in `~/.agents/skills` |
| Updating a skill in one harness leaves the others behind | Update once, all four see it |
| Agents don't know which MCP servers or plugins each harness has | `TOOLS.md` sums it up in about 3,000 tokens |
| Skills rarely ship with tags or categories | The catalog assigns a category and tags |

## Requirements

- Python 3.11 or later. Standard library only.
- Windows, macOS or Linux. On Windows it uses *junctions*, which need no administrator rights.
- At least one of the harnesses installed. Missing ones are skipped.

## Install

```bash
git clone https://github.com/L10IA/arconte-skills-manager.git
cd arconte-skills-manager
python install.py
```

`install.py`:

1. Copies the `arconte-skills-manager` skill into `~/.agents/skills`.
2. Creates your personal config at `~/.agents/skills-manager/config.json`.
3. Centralizes your skills. Removed copies are moved to `~/.agents/backups/<date>/` and never deleted.
4. Builds the catalog in `~/.agents/catalog/`.
5. Adds a short note to each harness's global instructions telling agents to read the catalog.
6. Schedules the automatic refresh.

Preview without touching anything:

```bash
python skills/arconte-skills-manager/scripts/skills_manager.py centralize --dry-run
```

`python install.py --no-autorefresh` installs without the scheduled task. `python install.py --uninstall` removes the task and the notes; it never deletes skills or the catalog.

### As a plugin

The repo ships the manifests each marketplace expects:

| Harness | Files |
|---|---|
| Claude Code | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` |
| Codex | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` |
| Antigravity | `plugin.json` |
| OpenCode | No manifest: it reads `~/.agents/skills` directly |

```text
# Claude Code
claude plugin marketplace add L10IA/arconte-skills-manager
claude plugin install arconte-skills-manager@arconte-skills-manager

# Codex
codex plugin marketplace add https://github.com/L10IA/arconte-skills-manager
codex plugin add arconte-skills-manager
```

The plugin only delivers the skill. To activate the manager, run `install.py` once, or ask your agent to *"install ARCONTE Skills Manager"*. After that you can uninstall the plugin, since the skill lives in the central folder. If you keep it, Claude, Codex and Antigravity will also show the plugin copy, prefixed `arconte-skills-manager:`.

## How each harness gets the skills

| Harness | Folder it reads | What the manager does |
|---|---|---|
| Codex | `~/.agents/skills` | Empties `~/.codex/skills` except `.system` (Codex built-ins) |
| OpenCode | `~/.agents/skills` | Empties `~/.config/opencode/skills` |
| Claude Code | `~/.claude/skills` | One link per skill to the central folder, except skills Claude already gets from a plugin or the app |
| Antigravity | `~/.gemini/config/skills` | One link per skill to the central folder (global path for the App, CLI and IDE) |

If a harness has a skill the central folder lacks, the manager **adopts** it: moves it to the central folder and leaves a link. If the central folder already has an identical copy, the duplicate is retired. If they differ, the central copy wins and the other goes to the backup as a **conflict**.

## The catalog

Written to `~/.agents/catalog/`:

| File | Purpose |
|---|---|
| `TOOLS.md` | Index for agents: skills by category, harness-only skills, MCP servers per harness with their tools, plugins |
| `SKILLS.md` | One line per skill with description and tags. Meant for grep, not for reading whole |
| `TAGS.md` | One line per tag with the skills that carry it |
| `INVENTARIO.md` | Human report: update channel of each skill, duplicates, last run |
| `tools.json` | The same data, machine-readable |

**Categories** are assigned in this order: your personal config, the source plugin's category, rules by id, rules by author, rules by text.

**Tags**: first the ones the skill declares in its frontmatter (`tags`, `keywords`, `trigger-keywords`, `category`, `domain`), then matches from the `defaults/tags.json` vocabulary in its id or description. At most 6 per skill.

Skills themselves are never modified, since updates would overwrite them.

## Automatic refresh

A scheduled task runs `skills_manager.py refresh` every 2 minutes:

- **Windows:** a Task Scheduler task with no window.
- **macOS:** a LaunchAgent, which also reacts instantly when the skills folders change.
- **Linux:** a crontab line.

`refresh` fingerprints the skills folders, installed plugins and configured MCP servers in about 0.15 s. If nothing changed, it exits. Otherwise it:

1. Waits until nothing has changed for 20 seconds, so it never adopts a half-finished install.
2. Centralizes.
3. Rebuilds the catalog.
4. Updates the notes.

It never touches the network.

## Commands

Path after install: `~/.agents/skills/arconte-skills-manager/scripts/skills_manager.py`.

| Command | What it does | Network |
|---|---|---|
| `setup` | Full install | No |
| `centralize [--dry-run]` | Adopts stray skills, retires duplicates, rebuilds links | No |
| `catalog` | Rebuilds the catalog | No |
| `distribute` | Writes or updates the note in each harness's instructions | No |
| `refresh [--force]` | All of the above, only if something changed | No |
| `update` | `npx skills update`, Claude plugin updates, Codex marketplace upgrades | Yes |
| `all` | `update` + `centralize` + `catalog` + `distribute` | Yes |
| `autorefresh install\|uninstall\|status` | Manages the scheduled task | No |
| `uninstall` | Removes the task and the notes | No |

## Personal config

`~/.agents/skills-manager/config.json` is never part of the repo. Every key is optional:

| Key | Purpose |
|---|---|
| `categories.overrides` | Pin a skill's category: `{"my-skill": "My category"}` |
| `categories.rules` | Your own rules, evaluated before the built-in ones |
| `categories.order` | New categories you add |
| `categories.plugin_categories` | Category per source plugin |
| `tags` | Your own vocabulary: `{"my-tag": ["regex"]}` |
| `mcp_descriptions` | Descriptions for your own MCP servers |
| `mirror_claude_plugins` | Claude plugins whose skills are copied to the central folder after updating, so other harnesses see them |
| `duplicate_aliases` | Folders that are the same skill under another name: `{"alias": "real-id"}` |
| `autorefresh_minutes` | Scheduled task interval |

## Security

- Nothing is ever deleted: removed copies go to `~/.agents/backups/`, and the link-removal routine refuses to touch real folders.
- `refresh` has no network access.
- Skill descriptions are third-party text, so they are stripped of HTML, links and code markup before agents read them.
- CI runs the tests on three operating systems plus a security audit and `gitleaks` over the full history, with read-only permissions and actions pinned by commit SHA.

Details in [SECURITY.md](SECURITY.md) (Spanish). Report vulnerabilities privately via **Report a vulnerability** in the Security tab.

## Development

```bash
git config core.hooksPath tools/hooks   # pre-commit security hook
python -m unittest discover -s tests -v
python tools/security_audit.py
```

Tests use a temporary `HOME` (the `ASM_HOME` variable) and never touch your machine. See [CONTRIBUTING.md](CONTRIBUTING.md) and the design notes in [docs/METODO.md](docs/METODO.md).

## License

MIT. See [LICENSE](LICENSE).

# Seguridad

## Qué hace en tu máquina

| Acción | Dónde | Salvaguarda |
|---|---|---|
| Mover carpetas de skills | Carpetas de skills de cada arnés → `~/.agents/skills` | Nunca borra: lo retirado se mueve a `~/.agents/backups/<fecha>/` |
| Crear y quitar enlaces | Carpetas de skills de Claude Code y Antigravity | `remove_link` se niega a actuar sobre carpetas reales y nunca toca el destino del enlace |
| Editar instrucciones globales | `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, `~/.config/opencode/AGENTS.md` si existe | Solo toca el bloque entre `<!-- arconte-skills-manager:start/end -->` y guarda `*.asm.bak` antes de escribir |
| Editar `~/.codex/config.toml` | Solo rutas `[[skills.config]]` que apuntaban a `~/.codex/skills` | Copia `config.toml.asm-<fecha>.bak` antes de escribir |
| Tarea programada | Programador de tareas, LaunchAgent o crontab del usuario | Sin privilegios de administrador. Solo ejecuta `refresh`, que no usa la red |
| Leer configuración | Archivos de configuración de los cuatro arneses | Solo extrae nombres de MCP, su estado y nombres y versiones de plugins. No copia comandos, URLs con parámetros, cabeceras ni variables de entorno al catálogo |

## Qué no hace

- No envía datos a ningún servicio. Los comandos `catalog`, `centralize`, `distribute` y `refresh` no usan la red.
- No lee ni copia credenciales. No abre `auth.json`, `.credentials.json` ni archivos `.env`.
- No ejecuta código de las skills que cataloga.

## Riesgos que debes conocer

1. **`update` y `all` ejecutan herramientas de terceros con red**: `npx -y skills@latest`, `claude plugin update` y `codex plugin marketplace upgrade`. Descargan código que luego leen tus agentes. Ejecútalos a sabiendas y revisa los avisos de auditoría que muestran (por ejemplo, los de Snyk en `npx skills`).
2. **Las descripciones de las skills son texto de terceros** y acaban en un archivo que leen los agentes. Para que no actúen como instrucciones, el catálogo quita HTML, enlaces y marcas de código, acota la longitud y lo advierte en la cabecera. Instala solo skills de fuentes en las que confíes.
3. **La carpeta central es compartida.** Una skill maliciosa instalada en un arnés queda disponible en los cuatro. Antes era igual en el arnés donde la instalabas; ahora su alcance es mayor.

## Datos personales

El repositorio no contiene datos personales. Todo lo específico de cada usuario (categorías propias, MCP propios, espejos de plugins, alias) vive en `~/.agents/skills-manager/config.json`, fuera del repo. El catálogo generado sí contiene rutas de tu equipo y los nombres de tus MCP y plugins, pero se queda en `~/.agents/catalog/`.

## Verificación antes de publicar

```bash
python -m unittest discover -s tests -v
python tools/security_audit.py --terms-file ../mis-terminos-privados.txt
```

`tools/security_audit.py` aplica las 7 categorías del verificador del pipeline de open source de ECC:

1. Secretos: claves de API, AWS, JWT, claves privadas, tokens de GitHub, OpenAI y Anthropic, webhooks…
2. Datos personales: correos personales, IP privadas y conexiones SSH.
3. Referencias internas: rutas de usuario de Windows, macOS y Linux.
4. Archivos peligrosos: `.env`, claves, `credentials.json`, sesiones…
5. Variables de entorno usadas.
6. Historial de git completo.
7. Archivos binarios que hay que abrir a mano.

Si tienes `gitleaks` instalado, lo ejecuta además sobre el historial y sobre el árbol de trabajo.

El archivo de términos privados contiene un término por línea: tu nombre, tu usuario del sistema, tus correos, tu empresa, el nombre del equipo… Debe estar **fuera** del repo; el script se niega a leerlo si está dentro. Los hallazgos se muestran truncados.

La auditoría también revisa el **autor y el committer de cada commit**. Solo admite direcciones que no exponen a nadie: `…@users.noreply.github.com`, `noreply@github.com`, `noreply@…` y dominios `.invalid`. Cualquier otra es un hallazgo crítico.

Un commit ya publicado que se haya revisado y aceptado, para no reescribir el historial, se anota con su SHA completo y el motivo en `tools/audit-acknowledged.txt`. Lo normal es corregir el autor antes de publicar, no añadir excepciones.

### Fusionar pull requests sin exponer el correo

Al fusionar, GitHub escribe en el commit el correo principal de tu cuenta, sea cual sea el método:

| Método | Dónde aparece tu correo |
|---|---|
| Squash o merge commit | Autor |
| Rebase | Committer |
| `--squash --author-email <noreply>` | GitHub rechaza la dirección noreply ("Invalid email address") si no tienes activado el correo privado |

La única solución es la de tu cuenta. **Antes de fusionar nada**, entra en GitHub → Settings → Emails y activa:

- **Keep my email addresses private**: GitHub usará tu dirección noreply en todas las operaciones que hace por ti, incluidas las fusiones.
- **Block command line pushes that expose my email**.

Después, fusiona con `gh pr merge <número> --squash --delete-branch`. La auditoría de la CI falla si algún commit vuelve a llevar un correo que no sea noreply.

## Protecciones del repositorio

| Capa | Qué hace |
|---|---|
| Hook `pre-commit` (`tools/hooks/pre-commit`) | Ejecuta la auditoría y `gitleaks git --staged` antes de cada commit. Se activa con `git config core.hooksPath tools/hooks` |
| CI (`.github/workflows/ci.yml`) | Tests en Windows, macOS y Linux. Auditoría y gitleaks sobre todo el historial. Permisos de solo lectura, sin secretos, `persist-credentials: false`, acciones fijadas por SHA y binario de gitleaks verificado con su SHA-256 |
| Dependabot (`.github/dependabot.yml`) | Propone actualizar cada semana las acciones fijadas por SHA |

Ajustes recomendados en GitHub (Settings → Code security, y Settings → Rules):

- Secret scanning y **push protection** activados.
- **Private vulnerability reporting** activado.
- Dependabot alerts activado.
- Regla para la rama `main`: exigir pull request y que pasen los checks `Tests` y `Auditoría de seguridad`, y bloquear el force push.

## Reportar una vulnerabilidad

No abras un issue público. Usa **Report a vulnerability** en la pestaña Security del repositorio. Si el problema expone información, describe el tipo de fallo y no el dato.

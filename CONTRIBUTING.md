# Contribuir

## Preparar el entorno

```bash
git clone https://github.com/L10IA/arconte-skills-manager.git
cd arconte-skills-manager
git config core.hooksPath tools/hooks   # activa el hook de seguridad
python -m unittest discover -s tests -v
```

No hay dependencias: Python 3.11+ y la biblioteca estándar. Para el escaneo completo instala [gitleaks](https://github.com/gitleaks/gitleaks).

Si quieres que el hook busque también tus datos personales, crea un archivo **fuera del repo** con un término por línea (nombre, usuario del sistema, correos, empresa, nombre del equipo) y exporta su ruta:

```bash
export ASM_PRIVATE_TERMS=~/.agents/skills-manager/private-terms.txt        # macOS / Linux
setx ASM_PRIVATE_TERMS "%USERPROFILE%\.agents\skills-manager\private-terms.txt"   # Windows
```

## Reglas

1. **Nada personal en el repo.** Las rutas de tu equipo, nombres, correos, tus MCP o tus categorías van en `~/.agents/skills-manager/config.json`, nunca en `defaults/`.
2. **Nunca borrar archivos del usuario.** Lo que se retira se mueve a `~/.agents/backups/`. Cualquier operación que mueva o enlace carpetas necesita un test.
3. **`refresh` no usa la red.** Lo ejecuta una tarea programada cada pocos minutos. Lo que descarga o ejecuta herramientas de terceros va en `update`.
4. **Solo biblioteca estándar.** Sin dependencias, así no hay nada que auditar en la cadena de suministro.
5. **Tests en un `HOME` temporal.** Usa la variable `ASM_HOME`, como en `tests/test_skills_manager.py`. Ningún test puede tocar la máquina real.
6. **Mensajes y documentación en español**, en frases cortas.

## Antes de abrir un pull request

```bash
python -m unittest discover -s tests -v
python tools/security_audit.py
```

La CI ejecuta lo mismo en Windows, macOS y Linux, con `gitleaks` sobre todo el historial. Además, falla si algún commit tiene un autor o un committer con un correo que no sea noreply. Configura tu identidad antes del primer commit:

```bash
git config user.email "<id>+<usuario>@users.noreply.github.com"
```

Quien mantiene el repo debe tener activado el correo privado en su cuenta de GitHub antes de fusionar. Si no, GitHub pone su correo en el commit de fusión, sea cual sea el método. Los detalles están en [SECURITY.md](SECURITY.md).

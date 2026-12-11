## Qué cambia

<!-- Describe el cambio y por qué hace falta. -->

## Cómo se ha probado

- [ ] `python -m unittest discover -s tests -v` pasa.
- [ ] Probado en: <!-- Windows / macOS / Linux -->

## Seguridad

- [ ] `python tools/security_audit.py --terms-file <archivo fuera del repo>` da PASS.
- [ ] No añade rutas de mi equipo, nombres, correos, tokens ni configuración personal (eso va en `~/.agents/skills-manager/config.json`).
- [ ] Si mueve o borra archivos del usuario, lo hace con backup y hay un test que lo cubre.
- [ ] Si añade comandos con red o herramientas de terceros, están fuera de `refresh` y documentados en `SECURITY.md`.

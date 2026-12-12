# Cambios

## 1.0.0

- Carpeta única de skills en `~/.agents/skills` para Claude Code, Codex, OpenCode y Antigravity, con adopción de skills sueltas, retirada de duplicados con backup y enlaces por skill.
- Catálogo `TOOLS.md`, `SKILLS.md`, `TAGS.md`, `INVENTARIO.md` y `tools.json` con categorías y tags.
- Actualización automática sin red mediante una huella, con espera a que terminen las instalaciones en curso.
- Configuración personal separada del repo.
- Manifiestos de plugin para Claude Code, Codex y Antigravity. La instalación por marketplace de Claude Code y Codex está probada contra el repo publicado.
- README en español e inglés (`README.en.md`).
- Seguridad:
  - Auditoría propia de 7 categorías.
  - Control de autores y committers: solo se admiten correos noreply, con una lista de excepciones revisadas.
  - Hook `pre-commit`.
  - CI con gitleaks verificado y acciones fijadas por SHA.
  - Dependabot.
- Rendimiento:
  - Caché de comparaciones por firma de metadatos.
  - Las copias del arnés se mueven antes de compararlas, así que las bloqueadas no se leen.
  - Comprobación de enlaces por su destino directo.
  - Huella que no sigue enlaces.
  - `centralize` pasa de 167 s a unos 4 s en un equipo con 392 skills, y `refresh` sin cambios tarda unos 0,15 s.

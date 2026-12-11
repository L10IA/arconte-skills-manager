"""Tests de ARCONTE Skills Manager sobre un HOME temporal (no toca la máquina real).

Ejecutar:  python -m unittest discover -s tests -v
"""
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "arconte-skills-manager", "scripts", "skills_manager.py")


def load_module(home):
    os.environ["ASM_HOME"] = home
    spec = importlib.util.spec_from_file_location("skills_manager_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_skill(path, name, desc, extra=""):
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write(f"---\nname: {name}\ndescription: {desc}\n{extra}---\n\n# {name}\n")


class SkillsManagerTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="asm-test-")
        h = self.home
        self.central = os.path.join(h, ".agents", "skills")
        make_skill(os.path.join(self.central, "shared"), "shared", "Skill compartida de testing con python.")
        # Copia idéntica en Codex, copia distinta en OpenCode, skill nueva en Claude.
        make_skill(os.path.join(h, ".codex", "skills", "shared"), "shared", "Skill compartida de testing con python.")
        make_skill(os.path.join(h, ".codex", "skills", ".system", "builtin"), "builtin", "Integrada de Codex.")
        make_skill(os.path.join(h, ".config", "opencode", "skills", "shared"), "shared", "Versión distinta.")
        make_skill(os.path.join(h, ".claude", "skills", "nueva"), "nueva", "Genera vídeo y audio.",
                   "metadata:\n  tags: [demo, Video Tools]\n")
        make_skill(os.path.join(h, ".gemini", "config", "skills", "solo-antigravity"), "solo-antigravity",
                   "Diseño web <b>con</b> `código` [enlace](http://x).")
        os.makedirs(os.path.join(h, ".gemini"), exist_ok=True)
        self.m = load_module(h)

    def tearDown(self):
        os.environ.pop("ASM_HOME", None)
        shutil.rmtree(self.home, ignore_errors=True)

    def age_everything(self, ts=1_000_000_000):
        """Simula que la instalación terminó hace tiempo."""
        for dp, dirs, files in os.walk(self.home):
            for n in dirs + files:
                p = os.path.join(dp, n)
                if not self.m.is_link(p):
                    os.utime(p, (ts, ts))

    def quiet(self, fn, *a, **k):
        with redirect_stdout(io.StringIO()):
            return fn(*a, **k)

    def test_dry_run_changes_nothing(self):
        before = sorted(os.listdir(os.path.join(self.home, ".claude", "skills")))
        r = self.quiet(self.m.centralize, True)
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, ".claude", "skills"))), before)
        self.assertEqual({a[0] for a in r["adopted"]}, {"nueva", "solo-antigravity"})
        self.assertFalse(os.path.exists(os.path.join(self.home, ".agents", "backups")))

    def test_centralize(self):
        r = self.quiet(self.m.centralize)
        c = self.central
        for sid in ("shared", "nueva", "solo-antigravity"):
            self.assertTrue(os.path.isfile(os.path.join(c, sid, "SKILL.md")), sid)
        # Codex y OpenCode quedan vacías salvo .system; la copia distinta va al backup como conflicto.
        self.assertEqual(os.listdir(os.path.join(self.home, ".codex", "skills")), [".system"])
        self.assertEqual(os.listdir(os.path.join(self.home, ".config", "opencode", "skills")), [])
        self.assertEqual(len(r["conflicts"]), 1)
        self.assertTrue(os.path.isdir(os.path.join(self.home, ".agents", "backups")))
        # Claude y Antigravity reciben enlaces a la central.
        for d in (os.path.join(self.home, ".claude", "skills"), os.path.join(self.home, ".gemini", "config", "skills")):
            for sid in ("shared", "nueva", "solo-antigravity"):
                p = os.path.join(d, sid)
                self.assertTrue(self.m.is_link(p), p)
                self.assertEqual(self.m.real(p), self.m.real(os.path.join(c, sid)))
        # Idempotente.
        r2 = self.quiet(self.m.centralize)
        self.assertFalse(any(r2[k] for k in ("adopted", "deduped", "conflicts", "linked", "unlinked", "errors")))

    def test_catalog_tags_and_sanitizing(self):
        self.quiet(self.m.centralize)
        data = self.quiet(self.m.catalog)
        by_id = {s["id"]: s for s in data["skills"]}
        self.assertIn("demo", by_id["nueva"]["tags"])
        self.assertIn("video-tools", by_id["nueva"]["tags"])
        self.assertIn("vídeo", by_id["nueva"]["tags"])
        desc = by_id["solo-antigravity"]["description"]
        self.assertNotIn("<b>", desc)
        self.assertNotIn("`", desc)
        self.assertNotIn("http://x", desc)
        cat = os.path.join(self.home, ".agents", "catalog")
        for f in ("TOOLS.md", "SKILLS.md", "TAGS.md", "INVENTARIO.md", "tools.json"):
            self.assertTrue(os.path.isfile(os.path.join(cat, f)), f)
        self.assertIn("Codex — integradas (.system)", data["harness_only_skills"])

    def test_distribute_is_idempotent_and_preserves_content(self):
        claude_md = os.path.join(self.home, ".claude", "CLAUDE.md")
        with open(claude_md, "w", encoding="utf-8") as fh:
            fh.write("# Mis reglas\n\nNo tocar.\n\n<!-- tool-catalog:start -->\nviejo\n<!-- tool-catalog:end -->\n")
        self.quiet(self.m.distribute)
        r = self.quiet(self.m.distribute)
        with open(claude_md, encoding="utf-8") as fh:
            txt = fh.read()
        self.assertIn("No tocar.", txt)
        self.assertNotIn("tool-catalog:start", txt)
        self.assertEqual(txt.count(self.m.BLOCK_START), 1)
        self.assertEqual(r["Claude Code"], "sin cambios")
        self.assertEqual(r["Codex"], "sin cambios")  # ya lo creó la primera pasada
        with open(os.path.join(self.home, ".codex", "AGENTS.md"), encoding="utf-8") as fh:
            self.assertIn(self.m.BLOCK_START, fh.read())

    def test_refresh_detects_new_skill_after_settle(self):
        self.assertEqual(self.m.refresh(force=True), "catálogo regenerado")
        self.assertEqual(self.m.refresh(), "sin cambios")
        new = os.path.join(self.home, ".claude", "skills", "recien-instalada")
        make_skill(new, "recien-instalada", "Recién instalada.")
        self.assertIn("en curso", self.m.refresh())  # espera a que termine la instalación
        self.age_everything()
        self.assertEqual(self.m.refresh(), "catálogo regenerado")
        self.assertTrue(os.path.isfile(os.path.join(self.central, "recien-instalada", "SKILL.md")))
        with open(os.path.join(self.home, ".agents", "catalog", "tools.json"), encoding="utf-8") as fh:
            tools = json.load(fh)
        self.assertIn("recien-instalada", [s["id"] for s in tools["skills"]])

    def test_hash_cache(self):
        d = os.path.join(self.home, "cacheada")
        make_skill(d, "cacheada", "Contenido A.")
        f = os.path.join(d, "SKILL.md")
        st = os.stat(f)
        h1 = self.m.tree_hash(d)
        # Mismo tamaño y misma fecha: se reutiliza el resultado guardado sin leer el archivo.
        with open(f, "r+", encoding="utf-8") as fh:
            txt = fh.read()
            fh.seek(0)
            fh.write(txt.replace("Contenido A.", "Contenido B."))
        os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertEqual(self.m.tree_hash(d), h1)
        # Cambia la fecha: se vuelve a leer y el resultado cambia.
        os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
        self.assertNotEqual(self.m.tree_hash(d), h1)
        self.assertEqual(self.m.tree_hash(d), self.m.tree_hash_uncached(d))
        # La caché se guarda y descarta carpetas que ya no existen.
        self.m.save_hash_cache()
        shutil.rmtree(d)
        self.m._hash_cache_dirty = True
        self.m.save_hash_cache()
        with open(self.m.HASH_CACHE_PATH, encoding="utf-8") as fh:
            self.assertNotIn(self.m.real(d), json.load(fh))

    def test_remove_link_refuses_real_dirs(self):
        d = os.path.join(self.home, "real")
        os.makedirs(d)
        with self.assertRaises(RuntimeError):
            self.m.remove_link(d)
        self.assertTrue(os.path.isdir(d))


if __name__ == "__main__":
    unittest.main()

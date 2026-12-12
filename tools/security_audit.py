#!/usr/bin/env python3
"""Auditoría de seguridad antes de publicar el repo.

Aplica las 7 categorías del verificador del pipeline de open source de ECC
(secretos, datos personales, referencias internas, archivos peligrosos, configuración,
historial de git y archivos ilegibles) y, si está instalado, gitleaks.

Uso:
  python tools/security_audit.py [--terms-file RUTA]

--terms-file (o la variable de entorno ASM_PRIVATE_TERMS): archivo FUERA del repo con términos
privados, uno por línea (tu nombre, usuario del sistema, correos, empresas, hosts). Nunca guardes
ese archivo dentro del repo.
Los hallazgos se muestran truncados para no volver a exponer el dato.
Sale con código 1 si hay hallazgos críticos.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}

SECRETS = {
    "api key": r"[A-Za-z0-9_]*(api[_-]?key|apikey|api[_-]?secret)[A-Za-z0-9_]*\s*[=:]\s*['\"]?[A-Za-z0-9+/=_-]{16,}",
    "aws key id": r"AKIA[0-9A-Z]{16}",
    "aws secret": r"(?i)(aws_secret_access_key|aws_secret)\s*[=:]\s*['\"]?[A-Za-z0-9+/=]{20,}",
    "url de base de datos con credenciales": r"(postgres|mysql|mongodb|redis)://[^:\s]+:[^@\s]+@[^\s'\"]+",
    "jwt": r"eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]+",
    "clave privada": r"-----BEGIN\s+(RSA\s+|EC\s+|DSA\s+|OPENSSH\s+)?PRIVATE KEY-----",
    "token de github": r"gh[pousr]_[A-Za-z0-9_]{36,}",
    "token fino de github": r"github_pat_[A-Za-z0-9_]{22,}",
    "secreto oauth de google": r"GOCSPX-[A-Za-z0-9_-]+",
    "webhook de slack": r"https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+",
    "sendgrid": r"SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}",
    "mailgun": r"key-[A-Za-z0-9]{32}",
    "openai/anthropic": r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}",
}
HEURISTIC = {"valor de alta entropía": r"(?m)^[A-Z_]+=[A-Za-z0-9+/=_-]{32,}$"}
PII = {
    "correo personal": r"[a-zA-Z0-9._%+-]+@(gmail|yahoo|hotmail|outlook|protonmail|icloud|live)\.(com|net|org|es|mx)",
    "ip privada": r"\b(192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)\b",
    "conexión ssh": r"ssh\s+[a-z]+@[0-9.]+",
}
INTERNAL = {
    "ruta de usuario linux": r"/home/(?!user/)[a-z][a-z0-9_-]*/",
    "ruta de usuario macos": r"/Users/(?!user/|<)[A-Za-z][A-Za-z0-9_-]*/",
    "ruta de usuario windows": r"[A-Za-z]:\\\\?Users\\\\?(?!<|user\b|USER\b)[A-Za-z]",
    # Concatenado para que este archivo no coincida consigo mismo.
    "carpeta de secretos": r"\." + "secrets/",
}
# Correos de autor y committer que no exponen a nadie. Cualquier otro en el historial es un hallazgo crítico.
SAFE_EMAIL = re.compile(r"(@users\.noreply\.github\.com|\.invalid|^noreply@github\.com|^no-?reply@[a-z0-9.-]+)$", re.I)
# Commits ya publicados con un autor revisado y aceptado (SHA completo y motivo). Ver SECURITY.md.
ACKNOWLEDGED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit-acknowledged.txt")

DANGEROUS = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|jks|map)|credentials\.json|service-account.*\.json|"
                       r"\.secrets|secrets|\.claude/settings\.json|sessions|node_modules|__pycache__|\.venv|venv)$")


def files():
    for dp, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in fs:
            yield os.path.join(dp, f)


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def is_text(data):
    if not data:
        return True
    if b"\x00" in data:
        return False
    ctl = sum(1 for b in data if b < 32 and b not in (9, 10, 13))
    return ctl == 0


def mask(s):
    s = s.strip()
    return (s[:4] + "…") if len(s) > 4 else "…"


def scan_text(name, text, patterns, findings, sev, cat):
    for label, pat in patterns.items():
        for m in re.finditer(pat, text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append((sev, cat, f"{name}:{line}", f"{label}: {mask(m.group(0))}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms-file", default=os.environ.get("ASM_PRIVATE_TERMS"),
                    help="también se lee de la variable de entorno ASM_PRIVATE_TERMS")
    a = ap.parse_args()
    terms = []
    if a.terms_file:
        tf = os.path.abspath(os.path.expanduser(a.terms_file))
        if tf.startswith(ROOT + os.sep):
            sys.exit("El archivo de términos privados no puede estar dentro del repo.")
        with open(tf, encoding="utf-8") as fh:
            terms = [t.strip() for t in fh if t.strip() and not t.startswith("#")]
    private = {f"término privado #{i + 1}": re.escape(t) for i, t in enumerate(terms)}

    findings, unreadable, n_text = [], [], 0
    for p in files():
        r = rel(p)
        if DANGEROUS.search(r):
            findings.append(("CRITICAL", "Archivos peligrosos", r, "no debe publicarse"))
        with open(p, "rb") as fh:
            data = fh.read()
        if not is_text(data):
            unreadable.append(r)
            continue
        n_text += 1
        text = data.decode("utf-8", errors="replace")
        scan_text(r, text, SECRETS, findings, "CRITICAL", "Secretos")
        scan_text(r, text, HEURISTIC, findings, "WARNING", "Secretos (heurística)")
        scan_text(r, text, PII, findings, "CRITICAL", "Datos personales")
        scan_text(r, text, INTERNAL, findings, "CRITICAL", "Referencias internas")
        if private:
            scan_text(r, text.lower(), {k: v.lower() for k, v in private.items()}, findings, "CRITICAL", "Datos personales")
        for m in re.finditer(r"os\.environ(?:\.get)?\(\s*[\"']([A-Z0-9_]+)", text):
            findings.append(("INFO", "Configuración", r, f"variable de entorno usada: {m.group(1)}"))

    # Historial de git: número de commits y los mismos patrones sobre todos los diffs.
    git = shutil.which("git")
    if git and os.path.isdir(os.path.join(ROOT, ".git")):
        count = subprocess.run([git, "-C", ROOT, "rev-list", "--count", "--all"], capture_output=True, text=True).stdout.strip()
        findings.append(("INFO", "Historial de git", "-", f"{count} commit(s) revisados"))
        hist = subprocess.run([git, "-C", ROOT, "log", "-p", "--all", "--no-color", "--format=commit %H%nAuthor: %an <%ae>"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        before = len(findings)
        scan_text("historial", hist, SECRETS, findings, "CRITICAL", "Historial de git")
        scan_text("historial", hist, PII, findings, "CRITICAL", "Historial de git")
        scan_text("historial", hist, INTERNAL, findings, "CRITICAL", "Historial de git")
        if private:
            scan_text("historial", hist.lower(), {k: v.lower() for k, v in private.items()}, findings, "CRITICAL",
                      "Historial de git")
        # Autores y committers: solo direcciones que no exponen a nadie (noreply).
        acknowledged = set()
        if os.path.isfile(ACKNOWLEDGED):
            with open(ACKNOWLEDGED, encoding="utf-8") as fh:
                acknowledged = {l.split()[0] for l in fh if l.strip() and not l.startswith("#")}
        log = subprocess.run([git, "-C", ROOT, "log", "--all", "--format=%H%x09%ae%x09%ce"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        for line in log.splitlines():
            sha, *emails = line.split("\t")
            for role, email in zip(("autor", "committer"), emails):
                if email and not SAFE_EMAIL.search(email):
                    if sha in acknowledged:
                        findings.append(("INFO", "Historial de git", sha[:7], f"{role} reconocido en audit-acknowledged.txt"))
                    else:
                        findings.append(("CRITICAL", "Historial de git", sha[:7],
                                         f"{role} con correo que no es noreply: {mask(email)}"))
        hist_hits = len(findings) - before
    else:
        hist_hits = None

    # gitleaks (opcional)
    gl = shutil.which("gitleaks")
    gl_res = "no instalado"
    if gl:
        outs = []
        scans = [["dir", ROOT]]
        if os.path.isdir(os.path.join(ROOT, ".git")):
            scans.insert(0, ["git", ROOT])  # todo el historial
        for args in scans:
            r = subprocess.run([gl] + args + ["--redact", "--no-banner", "--exit-code", "77"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode == 0:
                outs.append(f"{args[0]}: sin fugas")
            elif r.returncode == 77:
                outs.append(f"{args[0]}: FUGAS DETECTADAS")
                findings.append(("CRITICAL", "Secretos (gitleaks)", args[0], "ejecuta gitleaks a mano para ver el detalle"))
            else:  # gitleaks no pudo escanear: no se da por bueno
                outs.append(f"{args[0]}: ERROR {r.returncode}")
                findings.append(("CRITICAL", "Secretos (gitleaks)", args[0], f"gitleaks falló: {r.stderr.strip()[:200]}"))
        gl_res = "; ".join(outs)

    crit = [f for f in findings if f[0] == "CRITICAL"]
    warn = [f for f in findings if f[0] == "WARNING"]
    cats = ["Secretos", "Datos personales", "Referencias internas", "Archivos peligrosos", "Configuración",
            "Historial de git", "Secretos (gitleaks)"]
    print(f"Auditoría de seguridad · {n_text} archivos de texto · términos privados: {len(terms)}")
    for c in cats:
        cf = [f for f in findings if f[1].startswith(c) and f[0] != "INFO"]
        print(f"  {c:24s} {'FAIL' if any(f[0] == 'CRITICAL' for f in cf) else ('WARN' if cf else 'PASS')} ({len(cf)})")
    print(f"  {'Archivos ilegibles':24s} {'WARN' if unreadable else 'PASS'} ({len(unreadable)})")
    print(f"  gitleaks: {gl_res}")
    print(f"  historial: {'no hay repo git' if hist_hits is None else str(hist_hits) + ' hallazgos'}")
    for f in crit + warn:
        print(f"  [{f[0]}] {f[1]} · {f[2]} · {f[3]}")
    for f in findings:
        if f[0] == "INFO":
            print(f"  [INFO] {f[1]} · {f[2]} · {f[3]}")
    if unreadable:
        print("  Abre a mano los archivos binarios antes de publicar: " + ", ".join(unreadable))
    verdict = "FAIL" if crit else ("PASS WITH WARNINGS" if warn or unreadable else "PASS")
    print(f"VEREDICTO: {verdict}")
    return 1 if crit else 0


if __name__ == "__main__":
    sys.exit(main())

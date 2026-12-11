#!/usr/bin/env python3
"""Instalador de ARCONTE Skills Manager.

Uso:
  python install.py                    instala y programa la actualización automática
  python install.py --no-autorefresh   instala sin tarea programada
  python install.py --uninstall        quita la tarea programada y el aviso de las instrucciones
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "skills", "arconte-skills-manager", "scripts", "skills_manager.py")

if __name__ == "__main__":
    if sys.version_info < (3, 11):
        sys.exit("ARCONTE Skills Manager necesita Python 3.11 o posterior.")
    args = sys.argv[1:]
    if "--uninstall" in args:
        cmd = [sys.executable, SCRIPT, "uninstall"]
    else:
        cmd = [sys.executable, SCRIPT, "setup"] + [a for a in args if a == "--no-autorefresh"]
    sys.exit(subprocess.call(cmd))

"""Prüft beim Start, ob PyQt6 vorhanden ist, und bietet sonst die Installation an."""

import os
import shutil
import subprocess
import sys

from .i18n import _


def pyqt6_sicherstellen():
    """Fehlt PyQt6, wird es (nach Rückfrage) per Paketmanager installiert und kifix neu gestartet."""
    try:
        import PyQt6.QtWidgets  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("KIFIX_NEUSTART"):
        sys.exit(_("PyQt6 lässt sich auch nach der Installation nicht importieren. Bitte manuell prüfen."))
    pakete = (("pacman", ["-S", "--needed", "python-pyqt6"]), ("apt-get", ["install", "-y", "python3-pyqt6"]),
              ("dnf", ["install", "-y", "python3-pyqt6"]), ("zypper", ["install", "python3-qt6"]))
    for pm, args in pakete:
        if shutil.which(pm):
            break
    else:
        sys.exit(_("PyQt6 fehlt und es wurde kein bekannter Paketmanager gefunden. Bitte PyQt6 manuell installieren."))
    root = os.geteuid() == 0
    if sys.stdin.isatty() and sys.stderr.isatty():
        antwort = input(_("PyQt6 fehlt. Jetzt über {pm} installieren? [J/n] ", pm=pm))
        if antwort.strip().lower() in ("n", "nein"):
            sys.exit(1)
        prefix = [] if root else ["sudo"]
    elif root:
        prefix = []
    elif shutil.which("pkexec"):
        prefix = ["pkexec"]  # Start ohne Terminal (z. B. Startmenü): grafische Passwortabfrage
    else:
        sys.exit(_("PyQt6 fehlt. Bitte installieren:  sudo {befehl}", befehl=" ".join([pm] + args)))
    if subprocess.run(prefix + [pm] + args).returncode != 0:
        sys.exit(_("Installation von PyQt6 fehlgeschlagen. Auf Arch ggf. zuerst »sudo pacman -Syu« ausführen."))
    os.environ["KIFIX_NEUSTART"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)

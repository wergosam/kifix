"""Kommandozeile und Programmstart."""

import argparse
import os
import shlex
import shutil
import sys
import threading
from pathlib import Path

from .i18n import _, aufloesen, setze_sprache
from .konfig import VERSION, load_config
from .shellinit import SHELL_INIT, shell_init
from .system import ipc_senden


def nachricht_aus_argumenten(args):
    """Baut aus der Kommandozeile die Nachricht an das (neue oder laufende) kifix-Fenster."""
    words = args.befehl[1:] if args.befehl[:1] == ["--"] else args.befehl
    if args.chat:
        return {"aktion": "chat"}
    if args.anzeigen:
        return {"aktion": "anzeigen"}
    if words == ["-"]:
        if sys.stdin.isatty():
            print(_("Kein Text auf stdin. Beispiel:  befehl 2>&1 | kifix -"), file=sys.stderr)
            return None
        return {"aktion": "einfuegen", "fehler": sys.stdin.read()}
    fehler = ""
    if args.fehler_datei:
        try:
            with open(args.fehler_datei, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 200_000))   # bei sehr langer Ausgabe zählt das Ende
                fehler = f.read().decode("utf-8", errors="replace")
        except OSError as e:
            print(_("Fehlerdatei nicht lesbar: {fehler}", fehler=e), file=sys.stderr)
    befehl = words[0] if len(words) == 1 else shlex.join(words)
    if not (befehl or fehler or args.rc is not None):
        return {"aktion": "anzeigen"}
    nachricht = {"aktion": "befehl", "befehl": befehl, "rc": args.rc, "cwd": args.cwd or "", "fehler": fehler}
    if getattr(args, "pruefen", False):   # Ausgabe erklären/prüfen statt Fehler analysieren (Shell-Funktion »fxa«)
        nachricht["pruefen"] = True
        if getattr(args, "frage", None):
            nachricht["frage"] = args.frage
    return nachricht


def _datenverzeichnisse():
    """Alle XDG-Datenverzeichnisse, in denen ein Startmenü-Eintrag liegen kann."""
    home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    weitere = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    return [home] + [Path(d) for d in weitere if d]


def desktop_eintrag_vorhanden():
    """True, wenn irgendwo ein kifix.desktop installiert ist (Voraussetzung für die Portal-Anmeldung)."""
    return any((d / "applications" / "kifix.desktop").is_file() for d in _datenverzeichnisse())


def desktop_eintrag_installieren():
    """Legt kifix.desktop und das Icon im Home-Verzeichnis an (für den Start aus dem Quellordner)."""
    wurzel = Path(__file__).resolve().parent.parent
    home = _datenverzeichnisse()[0]
    starter = wurzel / "kifix.py"
    exec_zeile = f"python3 {shlex.quote(str(starter))}" if starter.is_file() else "python3 -m kifix"
    icon = "utilities-terminal"
    svg = wurzel / "data" / "kifix.svg"
    if svg.is_file():
        ziel_icon = home / "icons" / "hicolor" / "scalable" / "apps" / "kifix.svg"
        ziel_icon.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(svg, ziel_icon)
        icon = "kifix"
    vorlage = wurzel / "data" / "kifix.desktop"
    if vorlage.is_file():
        zeilen = vorlage.read_text(encoding="utf-8").splitlines()
        zeilen = [f"Exec={exec_zeile}" if z.startswith("Exec=kifix") and "--chat" not in z
                  else f"Exec={exec_zeile} --chat" if z.startswith("Exec=kifix --chat")
                  else z for z in zeilen]
        text = "\n".join(zeilen) + "\n"
    else:
        text = ("[Desktop Entry]\nType=Application\nName=kifix\nGenericName=KI-Shell-Assistent\n"
                f"Exec={exec_zeile}\nIcon={icon}\nTerminal=false\nCategories=System;Utility;\n"
                "StartupWMClass=kifix\n")
    ziel = home / "applications" / "kifix.desktop"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    return ziel


def portal_warnung_unterdruecken():
    """Ohne installiertes kifix.desktop meldet Qt beim Start eine harmlose Portal-Warnung; sie wird ausgeblendet."""
    if desktop_eintrag_vorhanden():
        return
    regeln = os.environ.get("QT_LOGGING_RULES", "")
    if "qt.qpa.services" not in regeln:
        os.environ["QT_LOGGING_RULES"] = (regeln + ";" if regeln else "") + "qt.qpa.services=false"


def sprache_aus_konfig():
    """Wählt die Sprache laut Einstellung (»auto« = Systemsprache); gilt für Hilfetexte, Meldungen und GUI."""
    try:
        wert = load_config().get("sprache", "auto")
    except Exception:
        wert = "auto"
    return setze_sprache(aufloesen(wert))


def main():
    sprache_aus_konfig()
    parser = argparse.ArgumentParser(
        prog="kifix",
        description=_("kifix – KI-Shell-Assistent (GUI). Ohne Argumente wird die Oberfläche geöffnet bzw. das "
                      "laufende Fenster angezeigt."))
    parser.add_argument("befehl", nargs=argparse.REMAINDER,
                        help=_("Befehl, der in die Eingabe übernommen wird; »-« liest einen Fehlertext von stdin"))
    parser.add_argument("--init", choices=sorted(SHELL_INIT), help=_("Shell-Integration (Befehle »fx«, »fxr«, »fxa«) ausgeben"))
    parser.add_argument("--rc", type=int, help=_("Exit-Code, mit dem der Befehl endete"))
    parser.add_argument("--cwd", help=_("Verzeichnis, in dem der Befehl lief"))
    parser.add_argument("--fehler-datei", dest="fehler_datei",
                        help=_("Datei mit der Fehlerausgabe des Befehls (startet die Analyse)"))
    parser.add_argument("--pruefen", action="store_true",
                        help=_("Ausgabe aus --fehler-datei erklären und prüfen, auch wenn der Befehl erfolgreich war"))
    parser.add_argument("--frage", help=_("Frage zur Ausgabe (zusammen mit --pruefen)"))
    parser.add_argument("--anzeigen", action="store_true", help=_("laufendes Fenster in den Vordergrund holen"))
    parser.add_argument("--chat", action="store_true", help=_("Fenster zeigen und den KI-Chat öffnen (für Tastenkürzel)"))
    parser.add_argument("--neue-instanz", action="store_true", help=_("nicht an ein laufendes Fenster weiterreichen"))
    parser.add_argument("--system", action="store_true", help=_("erkanntes System (Distribution, Paketmanager, Desktop, fehlende Werkzeuge) anzeigen"))
    parser.add_argument("--desktop-eintrag", dest="desktop_eintrag", action="store_true",
                        help=_("Startmenü-Eintrag und Icon im Home-Verzeichnis anlegen (für den Start aus dem Quellordner)"))
    parser.add_argument("--version", action="version", version=f"kifix {VERSION}")
    args = parser.parse_args()

    if args.init:
        print(shell_init(args.init))
        return 0

    if args.desktop_eintrag:
        print(_("Startmenü-Eintrag angelegt: {pfad}", pfad=desktop_eintrag_installieren()))
        return 0

    if args.system:
        from .systemprofil import system_profil_text

        print("\n".join(system_profil_text().split("; ")))
        return 0

    nachricht = nachricht_aus_argumenten(args)
    if nachricht is None:
        return 2
    if not args.neue_instanz and ipc_senden(nachricht):
        return 0   # ein laufendes kifix hat die Nachricht übernommen

    # Systemprofil im Hintergrund ermitteln, damit die erste KI-Anfrage nicht darauf warten muss
    from .systemprofil import system_profil

    threading.Thread(target=system_profil, daemon=True).start()

    # Qt wird erst hier geladen: --init, --version und die Weitergabe an ein laufendes Fenster brauchen es nicht.
    from .qtcheck import pyqt6_sicherstellen
    pyqt6_sicherstellen()
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication

    from .gui.hauptfenster import MainWindow
    from .gui.ipc import ipc_server_starten

    portal_warnung_unterdruecken()   # muss vor dem Erzeugen der QApplication geschehen
    app = QApplication(sys.argv[:1])
    app.setApplicationName("kifix")
    app.setDesktopFileName("kifix")
    win = MainWindow()
    server = None if args.neue_instanz else ipc_server_starten(win)
    win.show()
    if nachricht["aktion"] != "anzeigen":
        QTimer.singleShot(0, lambda: win.ipc_empfangen(nachricht))
    QTimer.singleShot(0, win.start_setup)
    code = app.exec()
    del server
    return code


if __name__ == "__main__":
    sys.exit(main())

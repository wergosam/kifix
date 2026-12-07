import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from argparse import Namespace
from pathlib import Path

import pytest

from kifix import cli, shellinit, system, VERSION

WURZEL = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- Shell-Integration

@pytest.mark.parametrize("shell, pruefen", [
    ("bash", ["bash", "-n"]),
    ("zsh", ["zsh", "-n"]),
    ("fish", ["fish", "--no-execute"]),
])
def test_shell_init_hat_gueltige_syntax(shell, pruefen, tmp_path):
    if not shutil.which(pruefen[0]):
        pytest.skip(f"{pruefen[0]} nicht installiert")
    datei = tmp_path / f"init.{shell}"
    datei.write_text(shellinit.shell_init(shell), encoding="utf-8")
    ergebnis = subprocess.run(pruefen + [str(datei)], capture_output=True, text=True)
    assert ergebnis.returncode == 0, ergebnis.stderr


@pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
def test_shell_init_ersetzt_platzhalter(shell):
    text = shellinit.shell_init(shell)
    assert "@KIFIX@" not in text and "@GUI@" not in text
    assert "fx" in text


def test_shell_befehl_bevorzugt_installiertes_kifix(monkeypatch):
    monkeypatch.setattr(shellinit.shutil, "which", lambda name: "/usr/bin/kifix")
    assert shellinit.kifix_befehl() == "kifix"


def test_shell_befehl_faellt_auf_startskript_zurueck(monkeypatch):
    monkeypatch.setattr(shellinit.shutil, "which", lambda name: None)
    befehl = shellinit.kifix_befehl()
    assert befehl.endswith("kifix.py") and sys.executable in befehl


def test_bash_hook_merkt_befehl_und_exit_code(tmp_path, monkeypatch):
    """Echter Lauf: die Funktion fx soll Befehl, Exit-Code und Verzeichnis an kifix übergeben."""
    if not shutil.which("bash"):
        pytest.skip("bash nicht installiert")
    aufruf = tmp_path / "aufruf.txt"
    falsches_kifix = tmp_path / "bin" / "kifix"
    falsches_kifix.parent.mkdir()
    falsches_kifix.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > {aufruf}\n')
    falsches_kifix.chmod(0o755)
    init = shellinit.SHELL_INIT["bash"].replace("@KIFIX@", "kifix")
    skript = (f'export PATH="{falsches_kifix.parent}:$PATH"\n{init}\n'
              '__KIFIX_CMD="false --flag"; __KIFIX_RC=1\nfx\nsleep 0.5\n')
    subprocess.run(["bash", "-c", skript], check=True, cwd=tmp_path)
    for _ in range(20):
        if aufruf.exists() and aufruf.read_text():
            break
        time.sleep(0.1)
    zeilen = aufruf.read_text().splitlines()
    assert "--rc" in zeilen and "1" in zeilen
    assert zeilen[-1] == "false --flag"


@pytest.mark.parametrize("shell", ["bash", "zsh"])
def test_shell_init_kennt_fxa_und_merkt_es_nicht_als_letzten_befehl(shell):
    text = shellinit.shell_init(shell)
    assert "fxa()" in text and "--pruefen" in text
    assert "fxa|fxa\\ *" in text   # »fx« soll nie »fxa …« als zuletzt gemerkten Befehl öffnen


def test_bash_fxa_uebergibt_ausgabe_auch_bei_erfolg(tmp_path):
    """Echter Lauf: fxa gibt Exit-Code weiter und schickt stdout+stderr samt --pruefen an kifix."""
    if not shutil.which("bash"):
        pytest.skip("bash nicht installiert")
    aufruf = tmp_path / "aufruf.txt"
    falsches_kifix = tmp_path / "bin" / "kifix"
    falsches_kifix.parent.mkdir()
    falsches_kifix.write_text(
        '#!/bin/sh\nprev=""\nfor a in "$@"; do\n'
        f'  [ "$prev" = "--fehler-datei" ] && {{ printf "DATEI:"; cat "$a"; }} >> {aufruf}\n'
        f'  printf "%s\\n" "$a" >> {aufruf}\n  prev="$a"\ndone\n')
    falsches_kifix.chmod(0o755)
    init = shellinit.SHELL_INIT["bash"].replace("@KIFIX@", "kifix")
    skript = (f'export PATH="{falsches_kifix.parent}:$PATH"\n{init}\n'
              "fxa bash -c 'echo hallo; echo warnung >&2; exit 0'\necho \"rc=$?\"\nsleep 0.6\n")
    erg = subprocess.run(["bash", "-c", skript], capture_output=True, text=True, cwd=tmp_path)
    assert "rc=0" in erg.stdout and "hallo" in erg.stdout
    for _ in range(20):
        if aufruf.exists() and "DATEI:" in aufruf.read_text():
            break
        time.sleep(0.1)
    text = aufruf.read_text()
    assert "--pruefen" in text and "hallo" in text and "warnung" in text


# ---------------------------------------------------------------- Kommandozeile

def args(**kw):
    standard = dict(befehl=[], chat=False, anzeigen=False, fehler_datei=None, rc=None, cwd=None,
                    pruefen=False, frage=None)
    standard.update(kw)
    return Namespace(**standard)


def test_nachricht_chat_und_anzeigen():
    assert cli.nachricht_aus_argumenten(args(chat=True)) == {"aktion": "chat"}
    assert cli.nachricht_aus_argumenten(args(anzeigen=True)) == {"aktion": "anzeigen"}
    assert cli.nachricht_aus_argumenten(args()) == {"aktion": "anzeigen"}


def test_nachricht_befehl_mit_rc_und_cwd():
    n = cli.nachricht_aus_argumenten(args(befehl=["--", "ls -l"], rc=2, cwd="/tmp"))
    assert n == {"aktion": "befehl", "befehl": "ls -l", "rc": 2, "cwd": "/tmp", "fehler": ""}


def test_nachricht_mehrere_woerter_werden_quotiert():
    n = cli.nachricht_aus_argumenten(args(befehl=["echo", "hallo welt"]))
    assert n["befehl"] == "echo 'hallo welt'"


def test_nachricht_fehlerdatei(tmp_path):
    datei = tmp_path / "fehler.txt"
    datei.write_text("error: kaputt", encoding="utf-8")
    n = cli.nachricht_aus_argumenten(args(befehl=["x"], fehler_datei=str(datei)))
    assert n["fehler"] == "error: kaputt"


def test_nachricht_pruefen_mit_frage(tmp_path):
    datei = tmp_path / "ausgabe.txt"
    datei.write_text("alles gut", encoding="utf-8")
    n = cli.nachricht_aus_argumenten(args(befehl=["--", "ls"], rc=0, pruefen=True, frage="Warum so lang?",
                                          fehler_datei=str(datei)))
    assert n["pruefen"] is True and n["frage"] == "Warum so lang?" and n["rc"] == 0 and n["fehler"] == "alles gut"
    assert "pruefen" not in cli.nachricht_aus_argumenten(args(befehl=["ls"]))


def test_nachricht_fehlerdatei_nimmt_bei_langer_ausgabe_das_ende(tmp_path):
    datei = tmp_path / "lang.txt"
    datei.write_text("ANFANG" + "x" * 300_000 + "ENDE", encoding="utf-8")
    fehler = cli.nachricht_aus_argumenten(args(befehl=["x"], fehler_datei=str(datei)))["fehler"]
    assert fehler.endswith("ENDE") and "ANFANG" not in fehler and len(fehler) == 200_000


def test_nachricht_stdin(monkeypatch):
    import io
    monkeypatch.setattr(sys, "stdin", io.StringIO("Fehlertext aus Pipe"))
    assert cli.nachricht_aus_argumenten(args(befehl=["-"])) == {"aktion": "einfuegen", "fehler": "Fehlertext aus Pipe"}


def test_start_ueber_modul_und_startskript():
    for aufruf in ([sys.executable, "-m", "kifix", "--version"], [sys.executable, str(WURZEL / "kifix.py"), "--version"]):
        erg = subprocess.run(aufruf, capture_output=True, text=True, cwd=WURZEL)
        assert erg.returncode == 0 and VERSION in erg.stdout, aufruf


def test_init_braucht_kein_qt():
    """--init muss auch ohne PyQt6 funktionieren (Shell-Start darf nicht an der GUI hängen)."""
    code = ("import sys; sys.modules['PyQt6'] = None; sys.argv = ['kifix', '--init', 'bash'];"
            "from kifix.cli import main; sys.exit(main())")
    erg = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=WURZEL)
    assert erg.returncode == 0 and "fxr" in erg.stdout, erg.stderr


# ---------------------------------------------------------------- Einzelinstanz (IPC)

def test_ipc_senden_ohne_laufende_instanz(tmp_path, monkeypatch):
    monkeypatch.setattr(system, "IPC_PFAD", str(tmp_path / "nichts.sock"))
    assert system.ipc_senden({"aktion": "anzeigen"}) is False


def test_ipc_senden_an_laufende_instanz(tmp_path, monkeypatch):
    pfad = str(tmp_path / "k.sock")
    monkeypatch.setattr(system, "IPC_PFAD", pfad)
    empfangen = []
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(pfad)
    srv.listen(1)

    def bedienen():
        conn, _ = srv.accept()
        empfangen.append(json.loads(conn.recv(4096).decode("utf-8")))
        conn.sendall(b"ok\n")
        conn.close()

    t = threading.Thread(target=bedienen, daemon=True)
    t.start()
    assert system.ipc_senden({"aktion": "chat"}) is True
    t.join(2)
    srv.close()
    assert empfangen == [{"aktion": "chat"}]

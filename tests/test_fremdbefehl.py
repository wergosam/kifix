from kifix import fremdbefehl as fb
from kifix.backends import build_user_message

MANJARO = {"familie": "arch", "name": "Manjaro Linux"}
UBUNTU = {"familie": "debian", "name": "Ubuntu 24.04 LTS"}
NICHTS = lambda n: None                    # kein Programm installiert
ALLES = lambda n: "/usr/bin/" + n          # jedes Programm vorhanden


def test_apt_update_unter_manjaro_wird_zu_pacman():
    erklaerung, befehle = fb.direktantwort("sudo apt update", MANJARO, NICHTS)
    assert "Debian-Familie" in erklaerung and "Manjaro" in erklaerung and "pacman" in erklaerung
    assert [b["befehl"] for b in befehle] == ["sudo pacman -Syu"]
    assert befehle[0]["riskant"] is False and "Teil-Updates" in befehle[0]["beschreibung"]


def test_installieren_entfernen_suchen():
    assert fb.direktantwort("apt install -y vlc git", MANJARO, NICHTS)[1][0]["befehl"] == "sudo pacman -S vlc git"
    assert fb.direktantwort("sudo dnf search htop", MANJARO, NICHTS)[1][0]["befehl"] == "pacman -Ss htop"
    assert fb.direktantwort("sudo zypper in htop", MANJARO, NICHTS)[1][0]["befehl"] == "sudo pacman -S htop"
    entfernen = fb.direktantwort("sudo apt-get purge foo", MANJARO, NICHTS)[1][0]
    assert entfernen["befehl"] == "sudo pacman -Rns foo" and entfernen["riskant"] is True


def test_umgekehrt_pacman_unter_ubuntu():
    assert fb.direktantwort("sudo pacman -Syu", UBUNTU, NICHTS)[1][0]["befehl"] == "sudo apt upgrade"
    assert fb.direktantwort("sudo pacman -S vlc", UBUNTU, NICHTS)[1][0]["befehl"] == "sudo apt install vlc"
    assert fb.direktantwort("pacman -Ss vlc", UBUNTU, NICHTS)[1][0]["befehl"] == "apt search vlc"


def test_sudo_optionen_werden_uebersprungen():
    assert fb.direktantwort("sudo -u root apt update", MANJARO, NICHTS) is not None
    assert fb.direktantwort("LANG=C sudo -E apt update", MANJARO, NICHTS) is not None


def test_keine_direktantwort_wenn_unklar():
    assert fb.direktantwort("apt update && apt upgrade", MANJARO, NICHTS) is None     # verkettet
    assert fb.direktantwort("sudo apt autoremove", MANJARO, NICHTS) is None           # Aktion unbekannt
    assert fb.direktantwort("sudo pacman -Syu", MANJARO, NICHTS) is None              # eigener Paketmanager
    assert fb.direktantwort("sudo apt update", MANJARO, ALLES) is None                # apt ist installiert
    assert fb.direktantwort("sudo apt update", {"familie": None, "name": "?"}, NICHTS) is None
    assert fb.direktantwort("ls -l", MANJARO, NICHTS) is None


def test_hinweis_fuer_ki():
    text = fb.hinweis_fuer_ki("sudo apt autoremove", MANJARO, NICHTS)
    assert "apt" in text and "Debian-Familie" in text and "pacman" in text
    assert fb.hinweis_fuer_ki("ls", MANJARO, NICHTS) == ""


def test_normalisiere_befehl():
    assert fb.normalisiere_befehl("sudo pacman \u2013Syu") == "sudo pacman -Syu"
    assert fb.normalisiere_befehl("ls \u2014\u2014all") == "ls --all"
    assert fb.normalisiere_befehl("echo \u201challo\u201d") == 'echo "hallo"'
    assert fb.normalisiere_befehl("pacman -Syu") == "pacman -Syu"


def test_bereinige_befehle_wirft_fremde_und_doppelte_raus():
    roh = [
        {"befehl": "sudo pacman \u2013Syu", "beschreibung": "a", "riskant": False},
        {"befehl": "sudo apt install foo", "beschreibung": "b", "riskant": False},
        {"befehl": "sudo pacman -Syu", "beschreibung": "c", "riskant": False},
        {"befehl": "sudo rm -rf /tmp/x", "beschreibung": "d", "riskant": False},
    ]
    sauber = fb.bereinige_befehle(roh, "arch", NICHTS)
    assert [b["befehl"] for b in sauber] == ["sudo pacman -Syu", "sudo rm -rf /tmp/x"]
    assert sauber[1]["riskant"] is True   # aus dem Muster berechnet, auch wenn die KI es nicht markiert hat


def test_versuchsliste_ohne_dopplungen_und_ohne_aktuellen_befehl():
    versuche = [("sudo apt update", 1)] * 4 + [("sudo apt-get update", 1)]
    msg = build_user_message("sudo apt update", 1, "", "fehler", 100, "/", versuche)
    assert msg.count("- sudo apt update") == 0 and msg.count("- sudo apt-get update (Exit-Code 1)") == 1
    nur_aktuell = build_user_message("sudo apt update", 1, "", "fehler", 100, "/", [("sudo apt update", 1)] * 3)
    assert "Bereits erfolglos" not in nur_aktuell


def test_frage_nach_anderer_distribution_wird_erkannt():
    from kifix.fremdbefehl import frage_fremde_familie as f
    assert f("wie heisst der befehl zum updaten auf suse", "arch") == "suse"
    assert f("Wie update ich Ubuntu?", "arch") == "debian"
    assert f("und was macht zypper dup?", "arch") == "suse"
    assert f("Wie installiere ich das mit pacman?", "arch") is None   # eigenes System
    assert f("Warum dauert das so lange?", "arch") is None
    assert f("adapt search", "arch") is None                           # nur ganze Wörter
    assert f("auf suse", None) is None


def test_frage_nach_suse_laesst_zypper_befehl_zu(server, cfg, monkeypatch):
    import json as _json
    from kifix import threads
    from kifix.threads import AnalyseThread

    monkeypatch.setattr(threads, "system_profil", lambda *a, **k: {"familie": "arch", "name": "Manjaro Linux"})
    server.antwort_text = _json.dumps({"erklaerung": "Auf openSUSE: zypper dup.", "befehle": [
        {"befehl": "sudo zypper dup", "beschreibung": "Update", "riskant": False}]})
    cfg["backend"] = "ollama"
    cfg["man_kontext"] = False
    msg = ("Befehl: sudo apt update\n\nSystem: Distribution: Manjaro; Paketmanager: pacman (nativ); "
           "WICHTIG: Schlage nur Befehle vor, die auf dieser Distribution funktionieren (Paketverwaltung mit "
           "pacman, nicht mit apt/zypper); Benutzer: normaler Benutzer\n\nFrage des Nutzers zur Ausgabe: auf suse?")
    th = AnalyseThread(1, cfg, msg, befehl="sudo apt update", pruefen=True, frage="wie heisst der befehl zum updaten auf suse")
    ergebnis = []
    th.done.connect(lambda jid, erkl, befehle: ergebnis.append(befehle))
    th.run()
    gesendet = server.anfragen[-1][2]["messages"][1]["content"]
    assert "WICHTIG: Schlage nur Befehle" not in gesendet
    assert "openSUSE" in gesendet and "nicht dieses System" in gesendet
    assert ergebnis and ergebnis[0][0]["befehl"] == "sudo zypper dup"


def test_ohne_fremdfrage_bleibt_zypper_befehl_gefiltert(server, cfg, monkeypatch):
    import json as _json
    from kifix import threads
    from kifix.threads import AnalyseThread
    from kifix import fremdbefehl

    monkeypatch.setattr(threads, "system_profil", lambda *a, **k: {"familie": "arch", "name": "Manjaro Linux"})
    monkeypatch.setattr("kifix.systemprofil.system_profil", lambda *a, **k: {"familie": "arch"})
    monkeypatch.setattr(fremdbefehl.shutil, "which", lambda p: None)
    server.antwort_text = _json.dumps({"erklaerung": "x", "befehle": [
        {"befehl": "sudo zypper dup", "beschreibung": "Update", "riskant": False}]})
    cfg["man_kontext"] = False
    th = AnalyseThread(1, cfg, "Befehl: ls", befehl="ls", pruefen=True, frage="Warum dauert das so lange?")
    ergebnis = []
    th.done.connect(lambda jid, erkl, befehle: ergebnis.append(befehle))
    th.run()
    assert ergebnis == [[]]

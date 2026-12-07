import json

from kifix import datenbank
from kifix.datenbank import Datenbank


def neue_db(tmp_path):
    return Datenbank(tmp_path / "test.db")


def test_befehl_speichern_und_im_verlauf_finden(tmp_path):
    db = neue_db(tmp_path)
    bid = db.befehl_speichern("pacman -Syu", "/home", 1, "error: failed to update", "pty")
    assert bid
    assert db.anzahl() == 1
    zeile = db.verlauf()[0]
    assert zeile["befehl"] == "pacman -Syu"
    assert zeile["exit_code"] == 1
    db.schliessen()


def test_ausgabe_nur_bei_fehlern_und_ohne_geheimnisse(tmp_path):
    db = neue_db(tmp_path)
    db.befehl_speichern("ok-befehl", "/", 0, "alles gut", "pty")
    db.befehl_speichern("kaputt", "/", 2, "error: password=geheim123 falsch", "pty")
    erste, zweite = db.verlauf()[1], db.verlauf()[0]
    assert erste["ausgabe"] == ""
    assert "geheim123" not in zweite["ausgabe"]
    assert "error" in zweite["ausgabe"]


def test_ausgabe_speichern_abschaltbar(tmp_path):
    db = neue_db(tmp_path)
    db.befehl_speichern("kaputt", "/", 2, "error: boom", "pty", ausgabe_speichern=False)
    assert db.verlauf()[0]["ausgabe"] == ""


def test_suche_im_verlauf(tmp_path):
    db = neue_db(tmp_path)
    db.befehl_speichern("ls -l", "/", 0, "", "pty")
    db.befehl_speichern("grep foo datei", "/", 1, "", "pty")
    assert [z["befehl"] for z in db.verlauf("GREP")] == ["grep foo datei"]


def test_analyse_und_bewaehrter_fix(tmp_path):
    db = neue_db(tmp_path)
    bid = db.befehl_speichern("pacman -Syu", "/", 1, "error: x", "pty")
    ids = db.analyse_speichern(bid, "Datenbank gesperrt", [
        {"befehl": "sudo rm /var/lib/pacman/db.lck", "beschreibung": "Sperre lösen", "riskant": True},
        {"befehl": "pgrep pacman", "beschreibung": "prüfen", "riskant": False},
    ])
    assert len(ids) == 2
    assert db.fix_bewaehrt("pgrep pacman") == 0
    db.vorschlag_ausgefuehrt(ids[1], 0)
    assert db.fix_bewaehrt("pgrep pacman") == 1
    db.vorschlag_ausgefuehrt(ids[0], 1)
    assert db.fix_bewaehrt("sudo rm /var/lib/pacman/db.lck") == 0
    assert db.verlauf()[0]["fix"] == "pgrep pacman"


def test_neue_analyse_ersetzt_offene_vorschlaege(tmp_path):
    db = neue_db(tmp_path)
    bid = db.befehl_speichern("x", "/", 1, "error", "pty")
    db.analyse_speichern(bid, "a", [{"befehl": "eins", "beschreibung": "", "riskant": False}])
    db.analyse_speichern(bid, "b", [{"befehl": "zwei", "beschreibung": "", "riskant": False}])
    n = db.con.execute("SELECT COUNT(*) FROM vorschlaege").fetchone()[0]
    assert n == 1


def test_eintrag_und_alles_loeschen(tmp_path):
    db = neue_db(tmp_path)
    a = db.befehl_speichern("a", "/", 0, "", "pty")
    db.befehl_speichern("b", "/", 0, "", "pty")
    db.eintrag_loeschen(a)
    assert db.anzahl() == 1
    db.alles_loeschen()
    assert db.anzahl() == 0


def test_altes_wird_automatisch_geloescht(tmp_path, monkeypatch):
    monkeypatch.setattr(datenbank, "MAX_EINTRAEGE", 5)
    db = neue_db(tmp_path)
    for i in range(12):
        db.befehl_speichern(f"befehl{i}", "/", 0, "", "pty")
    assert db.anzahl() == 5
    assert db.verlauf()[0]["befehl"] == "befehl11"


def test_chats_speichern_laden_loeschen(tmp_path):
    db = neue_db(tmp_path)
    inhalt = json.dumps([{"wer": "du", "text": "Wie packe ich aus?"}, {"wer": "ki", "text": "tar -xf datei.tar"}])
    cid = db.chat_speichern(None, "Entpacken", inhalt)
    assert cid
    assert [c["titel"] for c in db.chats_liste()] == ["Entpacken"]
    assert db.chat_laden(cid)["inhalt"] == inhalt
    db.chat_loeschen(cid)
    assert db.chats_liste() == []
    assert db.chat_laden(cid) is None


def test_chat_aktualisieren_legt_keinen_zweiten_an(tmp_path):
    db = neue_db(tmp_path)
    cid = db.chat_speichern(None, "Titel", "[]")
    assert db.chat_speichern(cid, "Neuer Titel", "[1]") == cid
    assert [c["titel"] for c in db.chats_liste()] == ["Neuer Titel"]


def test_alle_chats_loeschen(tmp_path):
    db = neue_db(tmp_path)
    db.chat_speichern(None, "a", "[]")
    db.chat_speichern(None, "b", "[]")
    db.chat_loeschen()
    assert db.chats_liste() == []


def test_max_chats(tmp_path, monkeypatch):
    monkeypatch.setattr(datenbank, "MAX_CHATS", 3)
    db = neue_db(tmp_path)
    for i in range(6):
        db.chat_speichern(None, f"chat{i}", "[]")
    assert len(db.chats_liste()) == 3


def test_db_datei_nur_fuer_den_benutzer(tmp_path):
    import stat
    db = neue_db(tmp_path)
    assert stat.S_IMODE((tmp_path / "test.db").stat().st_mode) & 0o077 == 0
    db.schliessen()


def test_unbenutzbare_db_wirft_nicht(tmp_path):
    datei = tmp_path / "keinordner"
    datei.write_text("x")
    db = Datenbank(datei / "unter" / "kifix.db")   # Ordner kann nicht angelegt werden
    assert db.con is None and db.fehler
    assert db.befehl_speichern("a", "/", 0, "", "pty") is None
    assert db.verlauf() == [] and db.anzahl() == 0


def test_kontext_fuer_ki_nennt_frueheren_fix(tmp_path):
    db = neue_db(tmp_path)
    bid = db.befehl_speichern("pacman -Syu", "/", 1, "error: failed to commit transaction (conflicting files)", "pty")
    ids = db.analyse_speichern(bid, "Konflikt", [{"befehl": "pacman -Syu --overwrite '*'", "beschreibung": "", "riskant": True}])
    db.vorschlag_ausgefuehrt(ids[0], 0)
    kontext, _anzahl = db.kontext_fuer_ki("pacman -Syu", "error: failed to commit transaction (conflicting files)")
    assert "overwrite" in kontext

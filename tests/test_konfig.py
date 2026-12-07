import json
import stat

from kifix import konfig


def test_standardwerte_ohne_datei():
    cfg = konfig.load_config()
    assert cfg["backend"] == "ollama"
    assert cfg["ollama"]["url"].startswith("http://")


def test_standardwerte_sind_unabhaengige_kopie():
    a = konfig.load_config()
    a["ollama"]["model"] = "geaendert"
    assert konfig.load_config()["ollama"]["model"] != "geaendert"


def test_speichern_und_laden(tmp_path):
    cfg = konfig.load_config()
    cfg["timeout"] = 12
    cfg["ollama"]["model"] = "mein-modell"
    konfig.save_config(cfg)
    neu = konfig.load_config()
    assert neu["timeout"] == 12
    assert neu["ollama"]["model"] == "mein-modell"


def test_konfig_datei_nur_fuer_den_benutzer():
    konfig.save_config(konfig.load_config())
    modus = stat.S_IMODE(konfig.CONFIG_FILE.stat().st_mode)
    assert modus & 0o077 == 0, "config.json darf für andere nicht lesbar sein (kann API-Keys enthalten)"


def test_teilweise_konfig_ergaenzt_standardwerte():
    konfig.CONFIG_DIR.mkdir(parents=True)
    konfig.CONFIG_FILE.write_text(json.dumps({"ollama": {"model": "x"}}), encoding="utf-8")
    cfg = konfig.load_config()
    assert cfg["ollama"]["model"] == "x"
    assert cfg["ollama"]["url"] == konfig.DEFAULTS["ollama"]["url"]   # fehlende Unterwerte bleiben erhalten


def test_kaputte_konfig_faellt_auf_standard_zurueck():
    konfig.CONFIG_DIR.mkdir(parents=True)
    konfig.CONFIG_FILE.write_text("{das ist kein json", encoding="utf-8")
    assert konfig.load_config()["backend"] == "ollama"


def test_alte_einstellung_wird_verworfen():
    konfig.CONFIG_DIR.mkdir(parents=True)
    konfig.CONFIG_FILE.write_text(json.dumps({"ollama_auto_update": True}), encoding="utf-8")
    assert "ollama_auto_update" not in konfig.load_config()


def test_alte_chat_sonderauswahl_wird_verworfen():
    """Chat und Fehleranalyse nutzen dieselbe KI: eine früher gespeicherte Chat-Auswahl darf nichts mehr bewirken."""
    konfig.CONFIG_DIR.mkdir(parents=True)
    konfig.CONFIG_FILE.write_text(json.dumps({"chat": {"backend": "openai", "modell": {"openai": "x"}}}),
                                  encoding="utf-8")
    cfg = konfig.load_config()
    assert "chat" not in cfg and "chat" not in konfig.DEFAULTS


def test_pty_modus_ist_standard():
    assert konfig.load_config()["pty_modus"] is True


def test_alte_konfig_mit_pty_aus_wird_einmalig_zurueckgesetzt():
    konfig.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    konfig.CONFIG_FILE.write_text(json.dumps({"pty_modus": False}), encoding="utf-8")
    cfg = konfig.load_config()
    assert cfg["pty_modus"] is True and cfg["pty_migriert"] is True


def test_pty_aus_bleibt_nach_der_migration_erhalten():
    konfig.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    konfig.CONFIG_FILE.write_text(json.dumps({"pty_modus": False, "pty_migriert": True}), encoding="utf-8")
    assert konfig.load_config()["pty_modus"] is False


def test_rueckfrage_wird_erkannt():
    r = konfig.RUECKFRAGE_PROMPT
    for text in (":: Proceed with package upgrade? [Y/n]", "Fortfahren? [J/n]", "Continue? [y/N]",
                 "Ok (y/n)?", "Proceed? [Y/n/?]"):
        assert r.search(text), text
    for text in ("fertig", "array[a/b]x", "Installiere Paket 3/4"):
        assert not r.search(text), text

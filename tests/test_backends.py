import json

import pytest

from kifix import backends
from kifix.backends import (analyse, ask_anthropic, ask_ollama, ask_openai, braucht_lokale_ki,
                            chat_ziel_text, fehler_mit_hinweis, keep_alive_sekunden, keep_alive_wert, kurzgrund,
                            ollama_chat_stream, ollama_fallback_bereit, ollama_vorwaermen, openai_chat_stream,
                            openai_modelle, waehle_backend)

ANTWORT_JSON = '{"erklaerung": "Test", "befehle": [{"befehl": "echo hi", "beschreibung": "x", "riskant": false}]}'


# ---------------------------------------------------------------- Auswahl des Backends

def test_ohne_api_key_wird_auf_ollama_ausgewichen(cfg):
    cfg["openai"]["api_key"] = ""
    cfg["backend"] = "openai"
    assert waehle_backend(cfg)[0] == "ollama"
    cfg["backend"] = "anthropic"
    assert waehle_backend(cfg)[0] == "ollama"


def test_mit_api_key_wird_das_gewaehlte_backend_benutzt(cfg):
    cfg["backend"] = "openai"
    assert waehle_backend(cfg)[0] == "openai"


def test_api_key_aus_umgebungsvariable(cfg, monkeypatch):
    cfg["backend"] = "anthropic"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-umgebung-1234567890abcdef")
    assert waehle_backend(cfg)[0] == "anthropic"


def test_unbekanntes_backend(cfg):
    cfg["backend"] = "gibtsnicht"
    with pytest.raises(RuntimeError):
        waehle_backend(cfg)
    assert braucht_lokale_ki(cfg) is True


def test_braucht_lokale_ki(cfg):
    cfg["backend"] = "openai"
    assert braucht_lokale_ki(cfg) is False
    cfg["backend"] = "ollama"
    assert braucht_lokale_ki(cfg) is True


def test_chat_ziel_text_nennt_externen_server(cfg):
    cfg["backend"] = "openai"
    assert "externen Server" in chat_ziel_text(cfg)
    cfg["backend"] = "ollama"
    assert "lokal" in chat_ziel_text(cfg)


# ---------------------------------------------------------------- Ollama (Fake-Server)

def test_ask_ollama_sendet_prompt_und_liefert_antwort(cfg, server):
    server.antwort_text = ANTWORT_JSON
    assert ask_ollama(cfg, "Befehl: ls") == ANTWORT_JSON
    methode, pfad, body, _ = server.anfragen[-1]
    assert (methode, pfad) == ("POST", "/api/chat")
    assert body["stream"] is True and body["format"] == "json"
    assert body["model"] == cfg["ollama"]["model"]
    assert body["messages"][-1] == {"role": "user", "content": "Befehl: ls"}
    assert body["messages"][0]["role"] == "system"


def test_analyse_komplett_ueber_fake_ollama(cfg, server):
    server.antwort_text = ANTWORT_JSON
    erklaerung, befehle = analyse(cfg, "Befehl: x")
    assert erklaerung == "Test" and befehle[0]["befehl"] == "echo hi"


def test_pruefmodus_nutzt_eigenen_system_prompt(cfg, server):
    """»Ausgabe prüfen« schickt den Prüf-Prompt (keine Fehlerannahme); ohne Angabe bleibt der Fehler-Prompt."""
    from kifix.konfig import PRUEF_PROMPT, SYSTEM_PROMPT
    server.antwort_text = ANTWORT_JSON
    analyse(cfg, "Befehl: ls")
    assert server.anfragen[-1][2]["messages"][0]["content"] == SYSTEM_PROMPT
    erklaerung, befehle = analyse(cfg, "Befehl: ls", pruefen=True)
    assert server.anfragen[-1][2]["messages"][0]["content"] == PRUEF_PROMPT
    assert erklaerung == "Test" and befehle[0]["befehl"] == "echo hi"


def test_pruefmodus_darf_ohne_befehle_antworten(cfg, server):
    server.antwort_text = '{"erklaerung": "Alles in Ordnung.", "befehle": []}'
    assert analyse(cfg, "Befehl: true", pruefen=True) == ("Alles in Ordnung.", [])


def test_system_prompt_wird_an_openai_und_anthropic_durchgereicht(cfg, server, monkeypatch):
    server.antwort_text = ANTWORT_JSON
    ask_openai(cfg, "x", system="PRUEFEN")
    assert server.anfragen[-1][2]["messages"][0] == {"role": "system", "content": "PRUEFEN"}
    cfg["anthropic"]["api_key"] = "sk-ant-test-1234567890abcdef"
    gesehen = {}
    monkeypatch.setattr(backends, "http_post_json",
                        lambda url, headers, payload, timeout: gesehen.update(payload=payload) or {"content": []})
    ask_anthropic(cfg, "x", system="PRUEFEN")
    assert gesehen["payload"]["system"] == "PRUEFEN"


def test_frage_des_nutzers_steht_in_der_nachricht_und_ist_bereinigt():
    msg = backends.build_user_message("ls", 0, "ausgabe", "", 1000, "/", [], frage="Warum langsam? token=abc123")
    assert "Frage des Nutzers zur Ausgabe: Warum langsam?" in msg
    assert "abc123" not in msg
    assert "Frage des Nutzers" not in backends.build_user_message("ls", 0, "ausgabe", "", 1000, "/", [])


def test_ollama_http_fehler_wird_zu_runtimeerror(cfg, server):
    server.fehlercode = 500
    with pytest.raises(RuntimeError, match="HTTP 500"):
        ask_ollama(cfg, "x")


def test_ollama_server_nicht_erreichbar(cfg):
    cfg["ollama"]["url"] = "http://127.0.0.1:9"   # Port 9 (discard) ist lokal nicht offen
    with pytest.raises(RuntimeError, match="Verbindung fehlgeschlagen"):
        ask_ollama(cfg, "x")


def test_ollama_chat_stream_liefert_teile_in_reihenfolge(cfg, server):
    server.antwort_text = "Hal|lo |Welt"
    teile = []
    ollama_chat_stream(cfg, [{"role": "user", "content": "hi"}], teile.append, lambda: False)
    assert teile == ["Hal", "lo ", "Welt"]
    assert server.anfragen[-1][2]["stream"] is True


def test_ollama_chat_stream_abbruch(cfg, server):
    server.antwort_text = "a|b|c"
    teile = []
    ollama_chat_stream(cfg, [{"role": "user", "content": "hi"}], teile.append, lambda: True)
    assert teile == []


def test_ollama_vorwaermen_nur_wenn_modell_da_ist(cfg, server):
    assert ollama_vorwaermen(cfg) is True
    assert server.anfragen[-1][1] == "/api/generate"
    server.modelle = ["anderes:latest"]
    assert ollama_vorwaermen(cfg) is False


def test_ollama_fallback_bereit(cfg, server):
    assert ollama_fallback_bereit(cfg) is True
    server.modelle = []
    assert ollama_fallback_bereit(cfg) is False
    cfg["ollama"]["url"] = "http://127.0.0.1:9"
    assert ollama_fallback_bereit(cfg) is False


# ---------------------------------------------------------------- OpenAI-kompatibel (Fake-Server)

def test_ask_openai_sendet_key_und_modell(cfg, server):
    server.antwort_text = ANTWORT_JSON
    assert ask_openai(cfg, "Befehl: ls") == ANTWORT_JSON
    _, pfad, body, header = server.anfragen[-1]
    assert pfad == "/v1/chat/completions"
    assert header["Authorization"] == "Bearer " + cfg["openai"]["api_key"]
    assert body["model"] == cfg["openai"]["model"]
    assert [m["role"] for m in body["messages"]] == ["system", "user"]


def test_ask_openai_ohne_key(cfg):
    cfg["openai"]["api_key"] = ""
    with pytest.raises(RuntimeError, match="API-Key"):
        ask_openai(cfg, "x")


def test_ask_openai_unerwartete_antwort(cfg, monkeypatch):
    monkeypatch.setattr(backends, "http_post_json", lambda *a, **k: {"unerwartet": True})
    with pytest.raises(RuntimeError, match="Unerwartete Antwort"):
        ask_openai(cfg, "x")


def test_openai_chat_stream(cfg, server):
    server.antwort_text = "Ein|e Ant|wort"
    teile = []
    openai_chat_stream(cfg, [{"role": "user", "content": "hi"}], teile.append, lambda: False)
    assert "".join(teile) == "Eine Antwort"


def test_openai_modelle_filtert_nicht_chat_modelle(cfg):
    assert openai_modelle(cfg) == ["modell-a", "modell-b"]


def test_openai_401_bekommt_tipp(cfg, server):
    server.fehlercode = 401
    with pytest.raises(RuntimeError) as exc:
        ask_openai(cfg, "x")
    assert "API-Key" in fehler_mit_hinweis(str(exc.value))


# ---------------------------------------------------------------- Anthropic (ohne echtes Netz)

def test_ask_anthropic_baut_anfrage_und_liest_textbloecke(cfg, monkeypatch):
    cfg["anthropic"]["api_key"] = "sk-ant-test-1234567890abcdef"
    gesehen = {}

    def fake(url, headers, payload, timeout):
        gesehen.update(url=url, headers=headers, payload=payload)
        return {"content": [{"type": "text", "text": "A"}, {"type": "tool_use"}, {"type": "text", "text": "B"}]}

    monkeypatch.setattr(backends, "http_post_json", fake)
    assert ask_anthropic(cfg, "frage") == "AB"
    assert gesehen["url"] == "https://api.anthropic.com/v1/messages"
    assert gesehen["headers"]["x-api-key"] == cfg["anthropic"]["api_key"]
    assert gesehen["payload"]["messages"] == [{"role": "user", "content": "frage"}]


def test_ask_anthropic_ohne_key(cfg):
    with pytest.raises(RuntimeError, match="API-Key"):
        ask_anthropic(cfg, "x")


# ---------------------------------------------------------------- kleine Helfer

def test_keep_alive():
    assert keep_alive_wert("10m") == "10m" and keep_alive_wert("-1") == -1 and keep_alive_wert("immer") == -1
    assert keep_alive_sekunden("10m") == 600 and keep_alive_sekunden("2h") == 7200
    assert keep_alive_sekunden("-1") is None
    assert keep_alive_sekunden("kaputt") == 300


def test_fehler_mit_hinweis():
    assert "Tipp" in fehler_mit_hinweis("HTTP 429: rate limit")
    assert "Tipp" in fehler_mit_hinweis('HTTP 404: {"error": "model_not_found"}')
    assert fehler_mit_hinweis("irgendwas anderes") == "irgendwas anderes"


def test_kurzgrund():
    assert kurzgrund("") == "unbekannter Fehler"
    assert len(kurzgrund("x" * 500)) == 110
    assert kurzgrund("erste\nzweite") == "erste"


def test_requests_enthalten_kein_klartext_passwort_im_log(cfg, server):
    """Die Nachricht an die KI wird vorher von Geheimnissen befreit (build_user_message), nicht erst im Backend."""
    from kifix.backends import build_user_message
    msg = build_user_message("curl -u admin:pass --password=geheim123 x", 1, "", "err", 4000, "/", [])
    server.antwort_text = ANTWORT_JSON
    ask_ollama(cfg, msg)
    assert "geheim123" not in json.dumps(server.anfragen[-1][2])


def test_ollama_analyse_streamt_und_schaltet_denken_ab(cfg, server):
    server.antwort_text = ANTWORT_JSON
    assert ask_ollama(cfg, "x") == ANTWORT_JSON
    body = server.anfragen[-1][2]
    assert body["stream"] is True and body["think"] is False
    assert body["options"]["num_predict"] == 1500


def test_ollama_teilantworten_werden_zusammengesetzt(cfg, server):
    server.antwort_text = '{"erklaerung": "a",|"befehle": []}'
    assert ask_ollama(cfg, "x") == '{"erklaerung": "a","befehle": []}'

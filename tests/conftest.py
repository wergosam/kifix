"""Gemeinsame Hilfen für die Tests: abgeschottete Ordner und ein Fake-Server für die KI-Schnittstellen."""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

# Tests aus dem Quellordner heraus starten, auch ohne Installation
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kifix import konfig  # noqa: E402


@pytest.fixture(autouse=True)
def abgeschottet(tmp_path, monkeypatch):
    """Kein Test darf die echte Konfiguration oder Datenbank des Benutzers berühren."""
    monkeypatch.setattr(konfig, "CONFIG_DIR", tmp_path / "config")
    monkeypatch.setattr(konfig, "CONFIG_FILE", tmp_path / "config" / "config.json")
    monkeypatch.setattr(konfig, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(konfig, "DB_FILE", tmp_path / "data" / "kifix.db")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    # Passwortspeicher und Schlüssel-Cache des Systems aus dem Spiel nehmen
    from kifix import backends

    monkeypatch.setattr(backends, "_keyring", None)
    monkeypatch.setattr(backends, "_key_cache", {})


class FakeServer:
    """Kleiner HTTP-Server, der die Schnittstellen von Ollama und OpenAI-kompatiblen Diensten nachbildet."""

    def __init__(self):
        self.anfragen = []   # (Methode, Pfad, JSON-Körper, Header)
        self.modelle = ["qwen2.5-coder:7b"]
        self.version = "0.40.1"
        self.antwort_text = "Hallo"
        self.fehlercode = None   # z. B. 401: alle Anfragen mit diesem HTTP-Status beantworten
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _senden(self, status, daten, typ="application/json"):
                roh = daten if isinstance(daten, bytes) else json.dumps(daten).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(roh)))
                self.end_headers()
                self.wfile.write(roh)

            def _koerper(self):
                laenge = int(self.headers.get("Content-Length") or 0)
                roh = self.rfile.read(laenge) if laenge else b""
                return json.loads(roh) if roh else None

            def do_GET(self):
                server.anfragen.append(("GET", self.path, None, dict(self.headers)))
                if server.fehlercode:
                    return self._senden(server.fehlercode, {"error": "abgelehnt"})
                if self.path == "/api/tags":
                    return self._senden(200, {"models": [{"name": m} for m in server.modelle]})
                if self.path == "/api/version":
                    return self._senden(200, {"version": server.version})
                if self.path == "/v1/models":
                    return self._senden(200, {"data": [{"id": "modell-a"}, {"id": "whisper-large"}, {"id": "modell-b"}]})
                self._senden(404, {"error": "unbekannt"})

            def do_POST(self):
                body = self._koerper()
                server.anfragen.append(("POST", self.path, body, dict(self.headers)))
                if server.fehlercode:
                    return self._senden(server.fehlercode, {"error": "abgelehnt"})
                stream = bool(body and body.get("stream"))
                if self.path == "/api/chat":
                    if not stream:
                        return self._senden(200, {"message": {"content": server.antwort_text}})
                    teile = [{"message": {"content": t}, "done": False} for t in server.antwort_text.split("|")]
                    teile.append({"done": True})
                    return self._senden(200, "".join(json.dumps(t) + "\n" for t in teile).encode("utf-8"),
                                        "application/x-ndjson")
                if self.path == "/api/generate":
                    return self._senden(200, {"done": True})
                if self.path == "/v1/chat/completions":
                    if not stream:
                        return self._senden(200, {"choices": [{"message": {"content": server.antwort_text}}]})
                    zeilen = [f"data: {json.dumps({'choices': [{'delta': {'content': t}}]})}\n\n"
                              for t in server.antwort_text.split("|")]
                    zeilen.append("data: [DONE]\n\n")
                    return self._senden(200, "".join(zeilen).encode("utf-8"), "text/event-stream")
                self._senden(404, {"error": "unbekannt"})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}"

    def stoppen(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def server():
    s = FakeServer()
    yield s
    s.stoppen()


@pytest.fixture
def cfg(server):
    """Konfiguration, in der Ollama und der OpenAI-kompatible Dienst auf den Fake-Server zeigen."""
    c = konfig.load_config()
    c["ollama"]["url"] = server.url
    c["openai"]["url"] = server.url + "/v1"
    c["openai"]["api_key"] = "sk-testschluessel-1234567890"
    c["timeout"] = 5
    return c


@pytest.fixture(autouse=True)
def deutsche_oberflaeche(monkeypatch):
    """Die Tests prüfen deutsche Texte; die Sprache wird nach jedem Test wieder zurückgesetzt."""
    from kifix import i18n

    monkeypatch.setenv("KIFIX_SPRACHE", "de")
    i18n.setze_sprache("de")
    yield
    i18n.setze_sprache("de")

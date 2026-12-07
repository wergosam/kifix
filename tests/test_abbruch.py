"""Abbruch einer laufenden KI-Anfrage (Knopf »KI stoppen«)."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from kifix import netz
from kifix.netz import Abbruch, Abgebrochen


@pytest.fixture
def langsamer_server():
    """Antwortet erst nach 8 Sekunden – wie ein lokales Modell, das lange rechnet."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            time.sleep(8)
            try:
                roh = json.dumps({"message": {"content": "{}"}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(roh)))
                self.end_headers()
                self.wfile.write(roh)
            except OSError:
                pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _in_thread(fn):
    ergebnis = {}

    def lauf():
        try:
            ergebnis["wert"] = fn()
        except BaseException as e:   # noqa: BLE001
            ergebnis["fehler"] = e

    t = threading.Thread(target=lauf, daemon=True)
    t.start()
    return t, ergebnis


def test_laufende_anfrage_wird_sofort_abgebrochen(langsamer_server):
    handle = Abbruch()

    def anfrage():
        netz.abbruch_setzen(handle)
        return netz.http_post_json(langsamer_server + "/api/chat", {}, {"x": 1}, 30)

    t0 = time.monotonic()
    t, erg = _in_thread(anfrage)
    time.sleep(0.5)
    handle.ausloesen()
    t.join(5)
    assert not t.is_alive()
    assert time.monotonic() - t0 < 4
    assert isinstance(erg.get("fehler"), Abgebrochen)


def test_bereits_ausgeloester_abbruch_sendet_nichts(server):
    handle = Abbruch()
    handle.ausloesen()
    netz.abbruch_setzen(handle)
    try:
        with pytest.raises(Abgebrochen):
            netz.http_post_json(server.url + "/api/chat", {}, {"x": 1}, 5)
    finally:
        netz.abbruch_setzen(None)
    assert server.anfragen == []


def test_ohne_abbruch_funktioniert_alles_wie_vorher(server):
    netz.abbruch_setzen(None)
    assert netz.http_post_json(server.url + "/api/chat", {}, {"x": 1}, 5)["message"]["content"] == "Hallo"


def test_analyse_thread_meldet_nach_abbruch_nichts(langsamer_server, cfg):
    from kifix.threads import AnalyseThread

    cfg["backend"] = "ollama"
    cfg["ollama"]["url"] = langsamer_server
    cfg["man_kontext"] = False
    ereignisse = []
    th = AnalyseThread(1, cfg, "Fehlertext", programm="", befehl="ls", fehler="x", pruefen=True)
    th.done.connect(lambda *a: ereignisse.append("done"))
    th.failed.connect(lambda *a: ereignisse.append("failed"))
    th.antwort.connect(lambda *a: ereignisse.append("antwort"))

    t0 = time.monotonic()
    t, __ = _in_thread(th.run)
    time.sleep(0.7)
    th.abbrechen()
    t.join(5)
    assert not t.is_alive()
    assert time.monotonic() - t0 < 4
    assert ereignisse == []

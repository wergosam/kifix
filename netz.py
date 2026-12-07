"""Einfache HTTP-Anfragen für die KI-Backends (mit Abbruchmöglichkeit)."""

import http.client
import json
import socket
import threading
import urllib.error
import urllib.request

from .i18n import _
from .konfig import VERSION


class Abgebrochen(Exception):
    """Die Anfrage wurde vom Benutzer abgebrochen (kein Fehler, es gibt nichts zu melden)."""


class Abbruch:
    """Handle, mit dem ein anderer Thread eine laufende Anfrage sofort beenden kann.

    Die Verbindung wird dazu von außen geschlossen; das unterbricht auch das Warten auf die Antwort. Ein lokales
    Ollama merkt den Abbruch und hört mit dem Rechnen auf.
    """

    def __init__(self):
        self.flag = False
        self._conn = None
        self._lock = threading.Lock()

    def binden(self, conn):
        with self._lock:
            self._conn = conn

    def ausloesen(self):
        with self._lock:
            self.flag = True
            conn = self._conn
        sock = getattr(conn, "sock", None)
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def pruefen(self):
        if self.flag:
            raise Abgebrochen()


_lokal = threading.local()


def abbruch_setzen(handle):
    """Legt fest, welches Abbruch-Handle für HTTP-Anfragen des *aktuellen Threads* gilt (``None`` = keins)."""
    _lokal.handle = handle


def _verbindungsklasse(basis):
    class Verbindung(basis):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            handle = getattr(_lokal, "handle", None)
            if handle is not None:
                handle.binden(self)

        def connect(self):
            handle = getattr(_lokal, "handle", None)
            if handle is not None:
                handle.pruefen()
            super().connect()
            if handle is not None:
                handle.pruefen()

    return Verbindung


_HttpVerbindung = _verbindungsklasse(http.client.HTTPConnection)
_HttpsVerbindung = _verbindungsklasse(http.client.HTTPSConnection)


class _HttpHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_HttpVerbindung, req)


class _HttpsHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_HttpsVerbindung, req)


def _anfrage(url, headers, payload):
    return urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": f"kifix/{VERSION}", **headers},
        method="POST",
    )


def _gesichert(handle, aktion):
    """Führt ``aktion(oeffnen)`` aus und übersetzt Netzwerkfehler und Abbruch in verständliche Ausnahmen."""
    opener = urllib.request.build_opener(_HttpHandler, _HttpsHandler) if handle is not None else None
    oeffnen = opener.open if opener is not None else urllib.request.urlopen
    try:
        if handle is not None:
            handle.pruefen()
        try:
            yield from aktion(oeffnen)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"HTTP {e.code}: {body}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(_("Verbindung fehlgeschlagen: {grund}", grund=e.reason)) from e
    except Abgebrochen:
        raise
    except Exception as e:
        if handle is not None and handle.flag:   # die geschlossene Verbindung ist die Folge des Abbruchs
            raise Abgebrochen() from e
        raise


def http_post_json(url, headers, payload, timeout):
    req = _anfrage(url, headers, payload)

    def aktion(oeffnen):
        with oeffnen(req, timeout=timeout) as resp:
            yield json.loads(resp.read().decode("utf-8"))

    for wert in _gesichert(getattr(_lokal, "handle", None), aktion):
        return wert


def http_post_zeilen(url, headers, payload, timeout):
    """POST mit zeilenweiser JSON-Antwort (NDJSON); liefert jedes Objekt, sobald es eintrifft.

    ``timeout`` gilt für die Pause zwischen zwei Daten, nicht für die Gesamtdauer: solange das Modell Text
    liefert, läuft die Anfrage weiter.
    """
    req = _anfrage(url, headers, payload)

    def aktion(oeffnen):
        try:
            with oeffnen(req, timeout=timeout) as resp:
                for zeile in resp:
                    zeile = zeile.strip()
                    if not zeile:
                        continue
                    try:
                        yield json.loads(zeile.decode("utf-8"))
                    except ValueError:
                        continue
        except TimeoutError as e:
            raise RuntimeError(_("Keine Antwort der KI für {t} s – Modell zu langsam oder Ollama hängt.",
                                 t=timeout)) from e

    yield from _gesichert(getattr(_lokal, "handle", None), aktion)

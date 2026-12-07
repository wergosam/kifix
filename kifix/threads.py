"""Qt-Hintergrund-Threads für KI-Anfragen und die Einrichtung der lokalen KI."""

import json
import subprocess
import time

from PyQt6.QtCore import QThread, pyqtSignal

from .backends import (
    anthropic_chat,
    ask_ollama,
    bereinigte_antwort,
    fehler_mit_hinweis,
    kurzgrund,
    ollama_chat_stream,
    ollama_fallback_bereit,
    ollama_vorwaermen,
    openai_chat_stream,
    parse_answer,
    redact,
    waehle_backend,
)
from .fremdbefehl import (WICHTIG_RE, direktantwort, frage_fremde_familie, fremdfrage_hinweis,
                          hinweis_fuer_ki)
from .i18n import _
from .konfig import PRUEF_PROMPT
from .mankontext import befehle_in_text, man_budget, man_kontext, programm_info
from .ollama import (
    OLLAMA_INSTALL_CMD,
    ollama_binary,
    ollama_installierte_version,
    ollama_modelle,
    ollama_modellname,
    ollama_server_starten,
    ollama_system_aktualisieren,
    ollama_update_pruefen,
    ollama_update_status,
    ollama_version_text,
    setup_lokale_ki,
)
from .netz import Abbruch, Abgebrochen, abbruch_setzen
from .systemprofil import system_profil


class AnalyseThread(QThread):
    done = pyqtSignal(int, str, list)
    failed = pyqtSignal(int, str)
    antwort = pyqtSignal(int, str, float)   # Job-ID, Rohantwort der KI, Dauer in Sekunden
    hinweis = pyqtSignal(int, str)          # Job-ID, Hinweis (z. B. Wechsel auf die lokale KI)
    nachricht = pyqtSignal(int, str)        # Job-ID, um Referenz erweiterte Nachricht an die KI

    def __init__(self, job_id, cfg, user_msg, parent=None, programm="", befehl="", fehler="", pruefen=False, frage=""):
        super().__init__(parent)
        self.job_id, self.cfg, self.user_msg = job_id, cfg, user_msg
        self.programm, self.befehl, self.fehler = programm, befehl, fehler
        self.pruefen = pruefen   # True: Ausgabe erklären/prüfen (eigener Prompt, auch ohne Fehler)
        self.frage = frage
        self._abbruch = Abbruch()

    def abbrechen(self):
        """Beendet die laufende Anfrage sofort; es werden keine Ergebnis-Signale mehr gesendet."""
        self._abbruch.ausloesen()

    def _zusatz(self):
        """Programm-Info und man-Optionen zum fehlgeschlagenen Programm (im Thread, `man` kann etwas dauern)."""
        if not self.cfg.get("man_kontext", True) or not self.programm:
            return ""
        teile = [programm_info(self.programm)]
        text, __ = man_kontext([self.programm], f"{self.befehl}\n{self.fehler}", man_budget(self.cfg))
        if text:
            teile.append(text)
        return redact("\n\n".join(t for t in teile if t))

    def run(self):
        abbruch_setzen(self._abbruch)
        try:
            self._ablauf()
        except Abgebrochen:
            pass
        finally:
            abbruch_setzen(None)

    def _ablauf(self):
        t0 = time.monotonic()
        fremd_key = None
        profil = system_profil()
        direkt = None if self.pruefen else direktantwort(self.befehl, profil)
        if direkt:   # Paketbefehl der falschen Distribution: die Lösung steht fest, keine KI-Anfrage nötig
            erklaerung, befehle = direkt
            self.hinweis.emit(self.job_id, _("Automatisch erkannt (falscher Paketmanager) – ohne KI-Anfrage beantwortet."))
            self.antwort.emit(self.job_id, json.dumps({"erklaerung": erklaerung, "befehle": befehle},
                                                      ensure_ascii=False, indent=2), time.monotonic() - t0)
            self.done.emit(self.job_id, erklaerung, befehle)
            return
        try:
            backend, ask = waehle_backend(self.cfg)
            fremd_key = frage_fremde_familie(self.frage, profil.get("familie"))
            if fremd_key:   # Frage nach einer anderen Distribution: deren Befehle sind hier die richtige Antwort
                self.user_msg = WICHTIG_RE.sub("", self.user_msg)
                fremd = fremdfrage_hinweis(fremd_key)
            else:
                fremd = "" if self.pruefen else hinweis_fuer_ki(self.befehl, profil)
            zusatz = "\n\n".join(t for t in (fremd, self._zusatz()) if t)
            self._abbruch.pruefen()
            if zusatz:
                self.user_msg += "\n\n" + zusatz
                self.nachricht.emit(self.job_id, self.user_msg)
            system = {"system": PRUEF_PROMPT} if self.pruefen else {}   # Standard-Prompt nur beim Fehlermodus
            try:
                roh = ask(self.cfg, self.user_msg, **system)
            except Abgebrochen:
                raise
            except Exception as e:
                if backend == "ollama" or not ollama_fallback_bereit(self.cfg):
                    raise
                self.hinweis.emit(
                    self.job_id,
                    _("Online-KI fehlgeschlagen ({grund}) – es antwortet die lokale KI ({modell}).",
                      grund=kurzgrund(str(e)), modell=self.cfg['ollama']['model']))
                roh = ask_ollama(self.cfg, self.user_msg, **system)
        except Abgebrochen:
            raise
        except Exception as e:  # Netzwerk- und Konfigurationsfehler gleich behandeln
            self.failed.emit(self.job_id, fehler_mit_hinweis(str(e)))
            return
        self._abbruch.pruefen()
        self.antwort.emit(self.job_id, roh, time.monotonic() - t0)
        try:
            erklaerung, befehle = bereinigte_antwort(*parse_answer(roh), fremd_erlaubt=bool(fremd_key))
        except Exception as e:  # ungültiges JSON o. Ä.; die Rohantwort ist bereits sichtbar
            self.failed.emit(self.job_id, str(e))
            return
        self.done.emit(self.job_id, erklaerung, befehle)


class WarmThread(QThread):
    fertig = pyqtSignal(str, bool)   # Modellname, Erfolg

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg

    def run(self):
        try:
            ok = ollama_vorwaermen(self.cfg)
        except Exception:
            ok = False
        self.fertig.emit(self.cfg["ollama"]["model"], ok)


class ChatThread(QThread):
    token = pyqtSignal(str)
    hinweis = pyqtSignal(str)
    fertig = pyqtSignal(bool, str)   # Erfolg, Fehlertext

    def __init__(self, cfg, messages, parent=None, frage="", vorherige=()):
        super().__init__(parent)
        self.cfg, self.messages = cfg, messages
        self.frage, self.vorherige = frage, list(vorherige)
        self._gesendet = False

    def _referenz(self, backend):
        """man-Optionsübersicht zu Programmen aus der Frage bzw. der letzten Antwort an die KI anhängen."""
        if not self.cfg.get("man_kontext", True):
            return
        progs = list(dict.fromkeys(befehle_in_text(self.frage) + self.vorherige))[:2]
        if not progs:
            return
        text, namen = man_kontext(progs, self.frage, 2200 if backend == "ollama" else 4500)
        if text:
            self.messages[0]["content"] += "\n\n" + text
            self.hinweis.emit(_("Kontext: Optionsübersicht aus der man-Seite zu {namen} mitgeschickt", namen=", ".join(namen)))

    def _tok(self, text):
        self._gesendet = True
        self.token.emit(text)

    def _ollama_chat(self):
        url, modell = self.cfg["ollama"]["url"], self.cfg["ollama"]["model"]
        modelle = ollama_modelle(url, timeout=2)
        if modelle is None:   # Server läuft nicht: lokal starten (kein Download, nur Start)
            binary = ollama_binary()
            if binary is None:
                raise RuntimeError(_("Ollama ist nicht installiert. Bitte in den Einstellungen "
                                     "»Lokale KI jetzt prüfen / installieren …« ausführen."))
            ollama_server_starten(binary, url, lambda _t: None, self.isInterruptionRequested)
            modelle = ollama_modelle(url, timeout=2) or []
        if ollama_modellname(modell) not in modelle:
            vorhanden = ", ".join(modelle) or _("keine")
            raise RuntimeError(
                _("Das Modell »{modell}« ist nicht installiert (vorhanden: {vorhanden}). Entweder in den "
                  "Einstellungen ein vorhandenes Modell eintragen oder »Lokale KI jetzt prüfen / "
                  "installieren …« ausführen (lädt das Modell einmalig).", modell=modell, vorhanden=vorhanden))
        ollama_chat_stream(self.cfg, self.messages, self._tok, self.isInterruptionRequested)

    def run(self):
        try:
            backend, __ = waehle_backend(self.cfg)
            self._referenz(backend)
            if backend == "ollama":
                self._ollama_chat()
            else:
                try:
                    if backend == "openai":
                        openai_chat_stream(self.cfg, self.messages, self._tok, self.isInterruptionRequested)
                    else:
                        self._tok(anthropic_chat(self.cfg, self.messages))
                except Exception as e:
                    # Online-KI nicht erreichbar/abgelehnt, noch nichts ausgegeben: lokale KI übernimmt
                    if self._gesendet or not ollama_fallback_bereit(self.cfg):
                        raise
                    self.hinweis.emit(_("Online-KI fehlgeschlagen ({grund}) – es antwortet die lokale KI ({modell}).",
                                        grund=kurzgrund(str(e)), modell=self.cfg['ollama']['model']))
                    ollama_chat_stream(self.cfg, self.messages, self._tok, self.isInterruptionRequested)
        except Exception as e:
            self.fertig.emit(False, fehler_mit_hinweis(str(e)))
            return
        self.fertig.emit(True, "")


class SetupThread(QThread):
    log = pyqtSignal(str)
    fortschritt = pyqtSignal(int, str)  # Prozent (-1 = unbestimmt), Text
    fertig = pyqtSignal(bool, str)

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg

    def run(self):
        try:
            meldung = setup_lokale_ki(self.cfg, self.log.emit, self.fortschritt.emit, self.isInterruptionRequested)
        except Exception as e:
            self.fertig.emit(False, str(e))
            return
        self.fertig.emit(True, meldung)


class UpdateCheckThread(QThread):
    """Fragt nur nach Versionen (nichts wird heruntergeladen oder verändert)."""
    fertig = pyqtSignal(dict)

    def run(self):
        try:
            binary, aktuell, neueste, eigen = ollama_update_status()
            self.fertig.emit({"binary": binary or "", "aktuell": aktuell, "neueste": neueste, "eigen": eigen})
        except Exception as e:
            self.fertig.emit({"fehler": str(e)})


class UpdateThread(QThread):
    """Lädt und integriert die neue Ollama-Version – wird nur nach ausdrücklicher Bestätigung gestartet."""
    fortschritt = pyqtSignal(int, str)
    fertig = pyqtSignal(bool, str)  # Erfolg, Meldung

    def __init__(self, cfg, system=False, parent=None):
        super().__init__(parent)
        self.cfg, self.system = cfg, system

    def run(self):
        try:
            if self.system:
                binary = ollama_system_aktualisieren(lambda _t: None, self.fortschritt.emit,
                                                     self.isInterruptionRequested, self.cfg["ollama"]["url"])
                neu = ollama_version_text(ollama_installierte_version(binary)) if binary else ""
            else:
                neu = ollama_update_pruefen(self.cfg, lambda _t: None, self.fortschritt.emit,
                                            self.isInterruptionRequested)
        except Exception as e:
            self.fertig.emit(False, str(e))
            return
        self.fertig.emit(True, _("Ollama auf Version {neu} aktualisiert.", neu=neu) if neu else _("Ollama ist schon aktuell."))


class SystemUpdateThread(QThread):
    """Aktualisiert eine systemweite Ollama-Installation mit dem offiziellen Skript (Root über pkexec)."""
    log = pyqtSignal(str)
    fertig = pyqtSignal(bool, str)

    def run(self):
        try:
            proc = subprocess.Popen(["pkexec", "sh", "-c", OLLAMA_INSTALL_CMD], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    errors="replace")
            for zeile in proc.stdout:
                if self.isInterruptionRequested():
                    proc.terminate()
                    break
                self.log.emit(zeile.rstrip())
            rc = proc.wait()
        except OSError as e:
            self.fertig.emit(False, str(e))
            return
        if rc == 0:
            self.fertig.emit(True, _("Ollama aktualisiert."))
        elif rc in (126, 127):
            self.fertig.emit(False, _("Authentifizierung abgebrochen oder pkexec nicht verfügbar."))
        else:
            self.fertig.emit(False, _("Das Installationsskript endete mit Code {rc}.", rc=rc))

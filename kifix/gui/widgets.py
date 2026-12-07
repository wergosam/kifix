"""Kleine Oberflächen-Bausteine: Vorschlagskarte, Chat-Verlauf, Chat-Export, Aktivitätsanzeige."""

import json
import math
import time
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..aktivitaet import dauer_text, spinner_zeichen
from ..i18n import _, anwenden
from ..system import chat_als_markdown


def app_icon():
    """Programmsymbol: das installierte »kifix«-Icon, sonst die SVG im Quellordner, sonst das Terminal-Symbol."""
    icon = QIcon.fromTheme("kifix")
    if icon.isNull():
        svg = Path(__file__).resolve().parents[2] / "data" / "kifix.svg"
        icon = QIcon(str(svg)) if svg.exists() else QIcon.fromTheme("utilities-terminal")
    return icon


class AktivitaetsAnzeige(QLabel):
    """Anzeige für die Statusleiste: animierter Spinner mit Text und Laufzeit, solange die KI arbeitet; danach
    kurz das Ergebnis (»✓ Analyse beendet (7 s)«). Mehrere Aufgaben (Analyse, Chat) können gleichzeitig laufen."""
    getickt = pyqtSignal(int)   # bei jedem Animationsbild (alle 100 ms) – z. B. für animierte Punkte an anderer Stelle

    FARBEN = {"ok": ("✓", "#27ae60"), "fehler": ("✗", "#c0392b"), "abbruch": ("■", "#6b86a3")}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._aufgaben = {}   # Name -> (Text, Startzeit); die zuletzt gestartete wird angezeigt
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self._ausblenden = QTimer(self)
        self._ausblenden.setSingleShot(True)
        self._ausblenden.timeout.connect(self.hide)
        self.setContentsMargins(8, 0, 8, 0)
        self.hide()

    def laeuft(self, name):
        return name in self._aufgaben

    def start(self, name, text):
        self._ausblenden.stop()
        self.setStyleSheet("")
        self._aufgaben[name] = (text, time.monotonic())
        if not self._timer.isActive():
            self._frame = 0
            self._timer.start()
        self._zeigen()
        self.show()

    def ende(self, name, text, status="ok", sichtbar_ms=8000):
        """Beendet die Aufgabe; ``status``: »ok«, »fehler« oder »abbruch«. Das Ergebnis bleibt kurz sichtbar."""
        eintrag = self._aufgaben.pop(name, None)
        if eintrag is None:
            return
        if self._aufgaben:      # eine andere Aufgabe läuft noch weiter
            self._zeigen()
            return
        self._timer.stop()
        symbol, farbe = self.FARBEN[status]
        self.setStyleSheet(f"color: {farbe};")
        self.setText(f"{symbol} {text} ({dauer_text(time.monotonic() - eintrag[1])})")
        self.show()
        self._ausblenden.start(sichtbar_ms)

    def _zeigen(self):
        if self._aufgaben:
            text, t0 = self._aufgaben[next(reversed(self._aufgaben))]
            self.setText(f"{spinner_zeichen(self._frame)} {text} … {dauer_text(time.monotonic() - t0)}")

    def _tick(self):
        self._frame += 1
        self._zeigen()
        self.getickt.emit(self._frame)


class SuggestionCard(QFrame):
    run_requested = pyqtSignal(str, bool, int)   # Befehl, riskant, Vorschlags-ID (-1 = keine)
    use_requested = pyqtSignal(str)

    def __init__(self, nr, eintrag, parent=None):
        super().__init__(parent)
        self.cmd = eintrag["befehl"]
        self.vorschlag_id = int(eintrag.get("id", -1))
        self.setFrameShape(QFrame.Shape.StyledPanel)

        lay = QVBoxLayout(self)
        kopf = QHBoxLayout()
        titel = QLabel("<b>" + _("Vorschlag {nr}", nr=nr) + "</b>")
        kopf.addWidget(titel)
        if eintrag["riskant"]:
            badge = QLabel(_("⚠ riskant"))
            badge.setStyleSheet("color: white; background: #c0392b; border-radius: 4px; padding: 1px 6px;")
            kopf.addWidget(badge)
        if eintrag.get("bewaehrt"):
            bewaehrt = QLabel(_("✔ schon {n}× geholfen", n=eintrag['bewaehrt']))
            bewaehrt.setStyleSheet("color: white; background: #1e8449; border-radius: 4px; padding: 1px 6px;")
            bewaehrt.setToolTip(_("Dieser Vorschlag hat laut lokaler Datenbank schon einmal mit Exit-Code 0 geendet."))
            kopf.addWidget(bewaehrt)
        kopf.addStretch(1)
        lay.addLayout(kopf)

        cmd_label = QLabel(self.cmd)
        cmd_label.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        cmd_label.setTextFormat(Qt.TextFormat.PlainText)
        cmd_label.setWordWrap(True)
        cmd_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        cmd_label.setStyleSheet("padding: 4px;")
        lay.addWidget(cmd_label)

        if eintrag["beschreibung"]:
            beschr = QLabel(eintrag["beschreibung"])
            beschr.setWordWrap(True)
            lay.addWidget(beschr)

        knoepfe = QHBoxLayout()
        self.btn_copy = QPushButton(_("Kopieren"))
        self.btn_use = QPushButton(_("In Eingabe übernehmen"))
        self.btn_run = QPushButton(_("Ausführen"))
        self.btn_copy.clicked.connect(self._copy)
        self.btn_use.clicked.connect(lambda: self.use_requested.emit(self.cmd))
        self.btn_run.clicked.connect(
            lambda: self.run_requested.emit(self.cmd, eintrag["riskant"], self.vorschlag_id))
        for b in (self.btn_copy, self.btn_use, self.btn_run):
            knoepfe.addWidget(b)
        knoepfe.addStretch(1)
        lay.addLayout(knoepfe)

    def _copy(self):
        QApplication.clipboard().setText(self.cmd)
        self.btn_copy.setText(_("Kopiert ✓"))
        QTimer.singleShot(1500, lambda: self.btn_copy.setText(_("Kopieren")))


class ChatVerlaufDialog(QDialog):
    """Liste der gespeicherten Chats: öffnen, als Markdown exportieren, löschen."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gespeicherte Chats")
        self.resize(580, 420)
        self.db, self.gewaehlt = db, None
        lay = QVBoxLayout(self)
        self.liste = QListWidget()
        self.liste.itemDoubleClicked.connect(lambda _i: self._oeffnen())
        lay.addWidget(self.liste, 1)
        zeile = QHBoxLayout()
        for text, fn in (("Öffnen", self._oeffnen), ("Als Markdown exportieren …", self._exportieren),
                         ("Löschen", self._loeschen), ("Alle löschen", self._alle_loeschen)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            zeile.addWidget(b)
        zeile.addStretch(1)
        schliessen = QPushButton("Schließen")
        schliessen.clicked.connect(self.reject)
        zeile.addWidget(schliessen)
        lay.addLayout(zeile)
        self._fuellen()
        anwenden(self)

    def _fuellen(self):
        self.liste.clear()
        for c in self.db.chats_liste():
            it = QListWidgetItem(f"{c['zeit'][:16]}   {c['titel'] or _('(ohne Titel)')}")
            it.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.liste.addItem(it)

    def _aktuelle_id(self):
        it = self.liste.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def _oeffnen(self):
        cid = self._aktuelle_id()
        if cid is not None:
            self.gewaehlt = cid
            self.accept()

    def _exportieren(self):
        cid = self._aktuelle_id()
        d = self.db.chat_laden(cid) if cid is not None else None
        if not d:
            return
        try:
            log = json.loads(d["inhalt"]).get("log", [])
        except ValueError:
            log = []
        chat_exportieren(self, log, d["titel"] or "kifix-Chat")

    def _loeschen(self):
        cid = self._aktuelle_id()
        if cid is not None:
            self.db.chat_loeschen(cid)
            self._fuellen()

    def _alle_loeschen(self):
        if self.liste.count() and QMessageBox.question(
                self, _("Alle löschen"), _("Alle gespeicherten Chats wirklich löschen?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.db.chat_loeschen(None)
            self._fuellen()


def chat_exportieren(parent, eintraege, titel="kifix-Chat"):
    """Fragt nach einer Zieldatei und schreibt den Chat als Markdown."""
    if not eintraege:
        QMessageBox.information(parent, _("Chat exportieren"), _("Der Chat ist noch leer."))
        return
    vorschlag = str(Path.home() / f"kifix-chat-{datetime.now().strftime('%Y-%m-%d')}.md")
    pfad, __ = QFileDialog.getSaveFileName(parent, _("Chat exportieren"), vorschlag,
                                          "Markdown (*.md);;Text (*.txt)")
    if not pfad:
        return
    try:
        Path(pfad).write_text(chat_als_markdown(eintraege, titel), encoding="utf-8")
    except OSError as e:
        QMessageBox.warning(parent, _("Chat exportieren"), _("Speichern fehlgeschlagen: {fehler}", fehler=e))


class Statusleiste(QStatusBar):
    """Statusleiste mit fester Reihenfolge: links die Aktivitätsanzeige (»⠋ KI analysiert … 7 s«), daneben die
    Meldung, rechts der Laufbalken.

    Die normale QStatusBar zeigt Permanent-Widgets immer rechts und blendet normale Widgets aus, sobald eine
    Meldung erscheint. Darum nimmt diese Leiste Meldungen selbst entgegen (``showMessage``/``clearMessage``
    funktionieren wie gewohnt, auch mit Zeitlimit) und zeigt sie in einem eigenen Label neben der Anzeige."""

    def __init__(self, links, rechts, parent=None):
        super().__init__(parent)
        self._text = QLabel()
        self._text.setContentsMargins(4, 0, 4, 0)
        self._text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # lange Meldung: Fenster nicht aufweiten
        zeile = QWidget()
        lay = QHBoxLayout(zeile)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(links)
        lay.addWidget(self._text, 1)
        self.addWidget(zeile, 1)
        self.addPermanentWidget(rechts)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.clearMessage)

    def showMessage(self, text, timeout=0):
        self._timer.stop()
        self._text.setText(text)
        if timeout > 0:
            self._timer.start(timeout)

    def clearMessage(self):
        self._timer.stop()
        self._text.clear()

    def currentMessage(self):
        return self._text.text()


class Laufbalken(QWidget):
    """Schmaler »beschäftigt«-Balken: ein Block läuft sanft hin und her. Anders als der Busy-Modus von
    QProgressBar (Tempo vom Theme vorgegeben, meist sehr schnell) lässt sich hier das Tempo einstellen."""

    PERIODE_MS = 2400   # ein Hin- und Rücklauf; größer = langsamer
    BLOCK = 0.35        # Breite des Blocks im Verhältnis zum Balken

    def __init__(self, parent=None, breite=120, hoehe=14):
        super().__init__(parent)
        self.setFixedSize(breite, hoehe)
        self._start = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self.update)

    def showEvent(self, event):
        self._start = time.monotonic()
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        maler = QPainter(self)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        rahmen = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        maler.setPen(QPen(QColor("#1b4f8a"), 1))
        maler.setBrush(QColor(59, 138, 217, 45))
        maler.drawRoundedRect(rahmen, 4, 4)
        phase = ((time.monotonic() - self._start) * 1000 % self.PERIODE_MS) / self.PERIODE_MS
        lage = (1 - math.cos(2 * math.pi * phase)) / 2          # 0 → 1 → 0, an den Enden sanft abbremsend
        block = rahmen.width() * self.BLOCK
        x = rahmen.left() + 1 + lage * (rahmen.width() - block - 2)
        maler.setPen(Qt.PenStyle.NoPen)
        maler.setBrush(QColor("#1e88e5"))
        maler.drawRoundedRect(QRectF(x, rahmen.top() + 1, block, rahmen.height() - 2), 3, 3)

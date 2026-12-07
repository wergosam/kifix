"""Hilfedialog: Inhaltsverzeichnis links, Hilfetext rechts, Suchfeld oben."""

from html import escape

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDesktopServices, QTextCursor, QTextDocument
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
)

from ..hilfe import abschnitte
from ..i18n import _, sprache
from ..konfig import VERSION
from .design import gedaempft


class HilfeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Hilfe zu kifix"))
        self.resize(940, 680)
        self.setModal(False)   # die Hilfe bleibt neben dem Hauptfenster offen

        self.suche = QLineEdit()
        self.suche.setClearButtonEnabled(True)
        self.suche.returnPressed.connect(self._weitersuchen)
        self.suche.textChanged.connect(self._neu_suchen)
        self.btn_zurueck = QPushButton("▲")
        self.btn_zurueck.setFixedWidth(34)
        self.btn_zurueck.clicked.connect(lambda: self._weitersuchen(rueckwaerts=True))
        self.btn_weiter = QPushButton("▼")
        self.btn_weiter.setFixedWidth(34)
        self.btn_weiter.clicked.connect(lambda: self._weitersuchen())
        self.treffer = QLabel()
        gedaempft(self.treffer)

        such_zeile = QHBoxLayout()
        such_zeile.addWidget(self.suche, 1)
        such_zeile.addWidget(self.btn_zurueck)
        such_zeile.addWidget(self.btn_weiter)
        such_zeile.addWidget(self.treffer)

        self.inhalt = QListWidget()
        self.inhalt.setMinimumWidth(190)
        self.inhalt.currentRowChanged.connect(self._abschnitt_gewaehlt)

        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)           # Anker springen wir selbst an, http(s)-Links öffnet der Browser
        self.browser.anchorClicked.connect(self._link)

        teiler = QSplitter(Qt.Orientation.Horizontal)
        teiler.addWidget(self.inhalt)
        teiler.addWidget(self.browser)
        teiler.setStretchFactor(0, 0)
        teiler.setStretchFactor(1, 1)
        teiler.setSizes([240, 700])

        self.version = QLabel(f"kifix {VERSION}")
        gedaempft(self.version)
        self.btn_zu = QPushButton(_("Schließen"))
        self.btn_zu.clicked.connect(self.close)
        unten = QHBoxLayout()
        unten.addWidget(self.version)
        unten.addStretch(1)
        unten.addWidget(self.btn_zu)

        lay = QVBoxLayout(self)
        lay.addLayout(such_zeile)
        lay.addWidget(teiler, 1)
        lay.addLayout(unten)

        self._abschnitte = []
        self.neu_laden()

    # ---------- Inhalt

    def neu_laden(self):
        """Baut Titel, Inhaltsverzeichnis und Text in der aktuellen Sprache neu auf (merkt sich die Stelle)."""
        aktuell = self._aktueller_anker()
        self.setWindowTitle(_("Hilfe zu kifix"))
        self.btn_zu.setText(_("Schließen"))
        self.suche.setPlaceholderText(_("Im Hilfetext suchen … (Enter = weiter)"))
        self.btn_zurueck.setToolTip(_("Vorheriger Treffer"))
        self.btn_weiter.setToolTip(_("Nächster Treffer"))
        self.treffer.clear()

        self._abschnitte = abschnitte(sprache())
        self.inhalt.blockSignals(True)
        self.inhalt.clear()
        for anker, titel, __ in self._abschnitte:
            eintrag = QListWidgetItem(titel)
            eintrag.setData(Qt.ItemDataRole.UserRole, anker)
            self.inhalt.addItem(eintrag)
        self.inhalt.blockSignals(False)

        self.browser.document().setDefaultStyleSheet(self._stylesheet())
        self.browser.setHtml(self._html())
        self.springe_zu(aktuell or (self._abschnitte[0][0] if self._abschnitte else None))

    def _stylesheet(self):
        grund = self.palette().alternateBase().color().name()
        return (f"h2 {{ margin-top: 22px; }} h3 {{ margin-top: 14px; }} "
                f"code, pre {{ font-family: monospace; background-color: {grund}; }} "
                f"pre {{ margin-top: 6px; margin-bottom: 6px; }} "
                f"th {{ background-color: {grund}; }} li {{ margin-bottom: 3px; }}")

    def _html(self):
        teile = []
        for anker, titel, html in self._abschnitte:
            # Der Anker steckt in der Überschrift: leere <a name>-Elemente übernimmt Qt nicht zuverlässig.
            teile.append(f'<h2><a name="{anker}">{escape(titel)}</a></h2>{html}<hr>')
        return "\n".join(teile)

    def _aktueller_anker(self):
        eintrag = self.inhalt.currentItem()
        return eintrag.data(Qt.ItemDataRole.UserRole) if eintrag is not None else None

    # ---------- Navigation

    def springe_zu(self, anker):
        """Zeigt den Abschnitt mit dem Anker (und markiert ihn im Inhaltsverzeichnis)."""
        if not anker:
            return
        for i in range(self.inhalt.count()):
            if self.inhalt.item(i).data(Qt.ItemDataRole.UserRole) == anker:
                self.inhalt.blockSignals(True)
                self.inhalt.setCurrentRow(i)
                self.inhalt.blockSignals(False)
                break
        self.browser.scrollToAnchor(anker)

    def _abschnitt_gewaehlt(self, zeile):
        if zeile >= 0:
            self.browser.scrollToAnchor(self.inhalt.item(zeile).data(Qt.ItemDataRole.UserRole))

    def _link(self, url):
        text = url.toString()
        if text.startswith("#"):
            self.springe_zu(text[1:])
        else:
            QDesktopServices.openUrl(url)

    # ---------- Suche

    def _neu_suchen(self):
        """Beim Tippen ab Textanfang suchen, damit der erste Treffer gezeigt wird."""
        cur = self.browser.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.Start)
        self.browser.setTextCursor(cur)
        if self.suche.text():
            self._weitersuchen()
        else:
            self.treffer.clear()

    def _weitersuchen(self, rueckwaerts=False):
        text = self.suche.text()
        if not text:
            return
        flags = QTextDocument.FindFlag.FindBackward if rueckwaerts else QTextDocument.FindFlag(0)
        if self.browser.find(text, flags):
            self.treffer.clear()
            return
        # Am Ende angekommen: von der anderen Seite weitersuchen
        cur = self.browser.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End if rueckwaerts else QTextCursor.MoveOperation.Start)
        self.browser.setTextCursor(cur)
        if self.browser.find(text, flags):
            self.treffer.setText(_("Von vorn begonnen") if not rueckwaerts else _("Von hinten begonnen"))
        else:
            self.treffer.setText(_("Nicht gefunden"))

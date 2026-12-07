"""Hauptfenster von kifix."""

import codecs
import fcntl
import json
import os
import pty
import re
import shutil
import signal
import struct
import subprocess
import termios
import time
from html import escape
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, QSocketNotifier, QStringListModel, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFontDatabase,
    QGuiApplication,
    QKeySequence,
    QShortcut,
    QTextCharFormat,
    QTextCursor,
    QTextOption,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDialog,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..aktivitaet import punkte
from ..backends import (
    CHAT_PROMPT,
    CHAT_VERLAUF_MAX,
    befehle_aus_antwort,
    braucht_lokale_ki,
    build_user_message,
    chat_ziel_text,
    keep_alive_sekunden,
    ki_ziel_text,
    redact,
    waehle_backend,
)
from ..datenbank import Datenbank, clean_for_ai, programm_von
from ..i18n import _, anwenden, aufloesen, ki_prompt, qt_standardtexte, setze_sprache
from ..konfig import (
    ANSI,
    DB_FILE,
    MAX_KEEP,
    PASSWORT_PROMPT,
    PRUEF_PROMPT,
    RISKANT,
    RUECKFRAGE_PROMPT,
    SUDO_RE,
    SYSTEM_PROMPT,
    TERMINALS,
    load_config,
    save_config,
)
from ..mankontext import befehle_in_text
from ..markdown import chat_zu_html
from ..ollama import OLLAMA_INSTALL_CMD, lokale_ki_bereit, ollama_modelle, ollama_version_text
from ..system import find_askpass, system_info
from ..threads import AnalyseThread, ChatThread, UpdateCheckThread, UpdateThread, WarmThread
from .ansi import ANSI16_DUNKEL, ANSI16_HELL, AnsiRenderer
from .design import design_anwenden, gedaempft
from .einstellungen import SettingsDialog
from .hilfedialog import HilfeDialog
from .setupdialog import SetupDialog
from .widgets import AktivitaetsAnzeige, ChatVerlaufDialog, Laufbalken, Statusleiste, SuggestionCard, app_icon, chat_exportieren


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("kifix – KI-Shell-Assistent")
        self.setWindowIcon(app_icon())
        self.resize(1000, 780)

        self.cfg = load_config()
        setze_sprache(aufloesen(self.cfg.get("sprache", "auto")))
        design_anwenden(QApplication.instance(), bool(self.cfg.get("dunkelmodus", False)))
        self.askpass = find_askpass()
        self.db = Datenbank()
        self.setsid = shutil.which("setsid")

        self.proc = None
        self._pty = None          # laufende PTY-Sitzung: {"proc", "master", "notifier", "timer"}
        self._gemischt = False    # True im Terminal-Modus (stdout und stderr gemischt)
        self._raw = ""            # rohe Terminal-Ausgabe des laufenden PTY-Befehls
        self._fs_angeboten = False
        self._befehl_id = None            # DB-ID des zuletzt ausgeführten Befehls
        self._vorschlag_id = None         # DB-ID des Vorschlags, der gerade ausgeführt wird
        self._analyse_befehl_id = None    # DB-ID, zu der die laufende Analyse gehört
        self._hist_treffer = 0
        self._cancelled = False
        self._out = ""
        self._err = ""
        self._cmd = ""
        self._cwd = ""
        self._last_rc = None
        self._pruef_modus = False   # True, solange/zuletzt »Ausgabe prüfen« (statt Fehleranalyse) lief
        self._last_failed_cmd = None
        self._chain = []          # bereits erfolglos versuchte (Befehl, Exit-Code)
        self._job_id = 0
        self._thread = None
        self._update_thread = None
        self._update_check_thread = None
        self._chat_thread = None
        self._chat_msgs = []      # Chat-Verlauf für die KI: [{"role": "user"/"assistant", "content": ...}]
        self._chat_antwort = ""   # Antwort, die gerade gestreamt wird
        self._chat_log = []       # Anzeige: [{"wer": "du"/"ki"/"fehler"/"info", "text": ...}]
        self._chat_id = None      # ID des gespeicherten Chats (None = noch nicht gespeichert)
        self.tray = None
        self._hilfe = None        # Hilfedialog (wird beim ersten Öffnen erzeugt)
        self._wirklich_beenden = False
        self._tray_hinweis_gezeigt = False
        self._ipc_puffer = {}
        self._warm = {}           # Ollama-Modell -> Zeitpunkt (monotonic) des letzten Vorladens
        self._warm_thread = None
        self._chat_timer = QTimer(self)
        self._chat_timer.setSingleShot(True)
        self._chat_timer.setInterval(60)
        self._chat_timer.timeout.connect(self._chat_render)

        self._build_ui()
        self._make_formats()

    # ---------- Aufbau

    def _build_ui(self):
        zentral = QWidget()
        self.setCentralWidget(zentral)
        lay = QVBoxLayout(zentral)

        self.tabs = QTabWidget()

        # Tab 1: Befehl ausführen
        tab_run = QWidget()
        run_lay = QVBoxLayout(tab_run)

        zeile1 = QHBoxLayout()
        self.cmd_edit = QLineEdit()
        self.cmd_edit.setPlaceholderText("Befehl eingeben, z. B.  sudo pacman -Syu  (Enter zum Ausführen)")
        self.cmd_edit.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.completer = QCompleter(QStringListModel(self.db.befehle_fuer_vervollstaendigung(), self))
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.cmd_edit.setCompleter(self.completer)
        self.cmd_edit.returnPressed.connect(self.on_run_clicked)
        self.btn_run = QPushButton("Ausführen")
        self.btn_run.clicked.connect(self.on_run_clicked)
        self.btn_cancel = QPushButton("Abbrechen")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel)
        self.btn_settings = QPushButton("⚙ Einstellungen")
        self.btn_settings.clicked.connect(self.open_settings)
        self.btn_hilfe = QPushButton("?")
        self.btn_hilfe.setToolTip("Hilfe anzeigen (F1)")
        self.btn_hilfe.setAccessibleName("Hilfe")
        self.btn_hilfe.setFixedWidth(max(28, self.btn_settings.sizeHint().height()))
        fett = self.btn_hilfe.font()
        fett.setBold(True)
        self.btn_hilfe.setFont(fett)
        self.btn_hilfe.clicked.connect(lambda: self.open_hilfe())
        zeile1.addWidget(self.cmd_edit, 1)
        zeile1.addWidget(self.btn_run)
        zeile1.addWidget(self.btn_cancel)
        zeile1.addWidget(self.btn_settings)
        zeile1.addWidget(self.btn_hilfe)
        run_lay.addLayout(zeile1)

        zeile2 = QHBoxLayout()
        zeile2.addWidget(QLabel("Ordner:"))
        self.cwd_edit = QLineEdit(str(Path.home()))
        btn_dir = QPushButton("Wählen …")
        btn_dir.clicked.connect(self.choose_dir)
        zeile2.addWidget(self.cwd_edit, 1)
        zeile2.addWidget(btn_dir)
        run_lay.addLayout(zeile2)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(5000)
        self.output.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.output.setPlaceholderText("Ausgabe des Befehls erscheint hier …")
        self.output.setTabStopDistance(self.output.fontMetrics().horizontalAdvance(" ") * 8)
        run_lay.addWidget(self.output, 1)

        eingabe_zeile = QHBoxLayout()
        self.eingabe = QLineEdit()
        self.eingabe.setPlaceholderText("Eingabe an das laufende Programm (Enter sendet) – nur im Terminal-Modus")
        self.eingabe.setEnabled(False)
        self.eingabe.returnPressed.connect(self.on_eingabe)
        self.btn_ctrl_c = QPushButton("Strg+C")
        self.btn_ctrl_c.setToolTip("Unterbrechen (SIGINT) wie im Terminal")
        self.btn_ctrl_c.clicked.connect(lambda: self._pty_send(b"\x03"))
        self.btn_ctrl_d = QPushButton("Strg+D")
        self.btn_ctrl_d.setToolTip("Ende der Eingabe (EOF)")
        self.btn_ctrl_d.clicked.connect(lambda: self._pty_send(b"\x04"))
        for b in (self.btn_ctrl_c, self.btn_ctrl_d):
            b.setEnabled(False)
        eingabe_zeile.addWidget(self.eingabe, 1)
        eingabe_zeile.addWidget(self.btn_ctrl_c)
        eingabe_zeile.addWidget(self.btn_ctrl_d)
        run_lay.addLayout(eingabe_zeile)

        zeile3 = QHBoxLayout()
        btn_clear = QPushButton("Ausgabe leeren")
        btn_clear.clicked.connect(self.output.clear)
        self.btn_analyse = QPushButton("KI-Analyse")
        self.btn_analyse.setEnabled(False)
        self.btn_analyse.clicked.connect(self.on_analyse_clicked)
        self.btn_analyse.setToolTip("Fehler analysieren (bei Exit-Code 0 wird stattdessen die Ausgabe geprüft)")
        self.btn_pruefen = QPushButton("Ausgabe prüfen")
        self.btn_pruefen.setEnabled(False)
        self.btn_pruefen.setToolTip(
            "Befehl und Ausgabe von der KI erklären und auf Auffälligkeiten prüfen lassen – auch ohne Fehlermeldung")
        self.btn_pruefen.clicked.connect(self.on_pruefen_clicked)
        self.btn_stop = QPushButton("KI stoppen")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setToolTip("Laufende KI-Analyse sofort abbrechen")
        self.btn_stop.clicked.connect(self.on_stop_analyse)
        btn_term = QPushButton("In Terminal öffnen")
        btn_term.setToolTip("Für Vollbild-Programme (vim, htop …): Befehl in Konsole/xterm usw. starten")
        btn_term.clicked.connect(lambda: self.open_terminal())
        zeile3.addWidget(btn_clear)
        zeile3.addWidget(self.btn_analyse)
        zeile3.addWidget(self.btn_pruefen)
        zeile3.addWidget(self.btn_stop)
        zeile3.addWidget(btn_term)
        zeile3.addStretch(1)
        run_lay.addLayout(zeile3)
        self.frage_edit = QLineEdit()
        self.frage_edit.setPlaceholderText("Frage zur Ausgabe (optional), z. B. »Warum dauert das so lange?« – Enter = Ausgabe prüfen")
        self.frage_edit.setClearButtonEnabled(True)
        self.frage_edit.returnPressed.connect(self.on_pruefen_clicked)
        run_lay.addWidget(self.frage_edit)

        # Tab 2: Fehlertext einfügen
        tab_paste = QWidget()
        paste_lay = QVBoxLayout(tab_paste)
        self.paste_cmd = QLineEdit()
        self.paste_cmd.setPlaceholderText("Befehl, der den Fehler verursacht hat (optional)")
        self.paste_text = QPlainTextEdit()
        self.paste_text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.paste_text.setPlaceholderText("Fehlermeldung aus dem Terminal hier einfügen …")
        pz = QHBoxLayout()
        btn_clip = QPushButton("Aus Zwischenablage einfügen")
        btn_clip.clicked.connect(lambda: self.paste_text.setPlainText(QApplication.clipboard().text()))
        btn_paste_go = QPushButton("Analysieren")
        btn_paste_go.clicked.connect(lambda: self.on_paste_analyse())
        btn_paste_pruefen = QPushButton("Ausgabe prüfen")
        btn_paste_pruefen.setToolTip("Eingefügten Text als normale Ausgabe erklären und prüfen (keine Fehleranalyse)")
        btn_paste_pruefen.clicked.connect(lambda: self.on_paste_analyse(pruefen=True))
        pz.addWidget(btn_clip)
        pz.addWidget(btn_paste_go)
        pz.addWidget(btn_paste_pruefen)
        pz.addStretch(1)
        self.paste_frage = QLineEdit()
        self.paste_frage.setPlaceholderText("Frage zur Ausgabe (optional, nur für »Ausgabe prüfen«)")
        paste_lay.addWidget(self.paste_cmd)
        paste_lay.addWidget(self.paste_text, 1)
        paste_lay.addWidget(self.paste_frage)
        paste_lay.addLayout(pz)

        # Tab 3: Verlauf (Datenbank)
        tab_hist = QWidget()
        hist_lay = QVBoxLayout(tab_hist)
        such_zeile = QHBoxLayout()
        self.hist_suche = QLineEdit()
        self.hist_suche.setPlaceholderText("Suchen in Befehlen, Fehlermeldungen und Erklärungen …")
        self.hist_suche.setClearButtonEnabled(True)
        self.hist_suche.textChanged.connect(self.refresh_history)
        btn_refresh = QPushButton("Aktualisieren")
        btn_refresh.clicked.connect(self.refresh_history)
        such_zeile.addWidget(self.hist_suche, 1)
        such_zeile.addWidget(btn_refresh)
        hist_lay.addLayout(such_zeile)

        self.hist_tabelle = QTableWidget(0, 4)
        self.hist_tabelle.setHorizontalHeaderLabels(["Zeit", "Befehl", "Exit", "Behoben durch"])
        self.hist_tabelle.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.hist_tabelle.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.hist_tabelle.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.hist_tabelle.verticalHeader().hide()
        kopf = self.hist_tabelle.horizontalHeader()
        kopf.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        kopf.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        kopf.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        kopf.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.hist_tabelle.itemSelectionChanged.connect(self.on_hist_selected)
        self.hist_tabelle.cellDoubleClicked.connect(lambda *__: self.hist_use())
        self.hist_detail = QPlainTextEdit()
        self.hist_detail.setReadOnly(True)
        self.hist_detail.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        hist_split = QSplitter(Qt.Orientation.Vertical)
        hist_split.addWidget(self.hist_tabelle)
        hist_split.addWidget(self.hist_detail)
        hist_split.setSizes([260, 140])
        hist_lay.addWidget(hist_split, 1)

        hist_knoepfe = QHBoxLayout()
        btn_hist_use = QPushButton("In Eingabe übernehmen")
        btn_hist_use.clicked.connect(self.hist_use)
        btn_hist_del = QPushButton("Eintrag löschen")
        btn_hist_del.clicked.connect(self.hist_delete)
        btn_hist_clear = QPushButton("Alles löschen …")
        btn_hist_clear.clicked.connect(self.hist_clear_all)
        self.hist_info = QLabel()
        gedaempft(self.hist_info)
        hist_knoepfe.addWidget(btn_hist_use)
        hist_knoepfe.addWidget(btn_hist_del)
        hist_knoepfe.addWidget(btn_hist_clear)
        hist_knoepfe.addStretch(1)
        hist_knoepfe.addWidget(self.hist_info)
        hist_lay.addLayout(hist_knoepfe)
        self._hist_rows = {}

        # Tab 4: KI-Chat (gezielt nach Kommandozeilen-Befehlen fragen)
        tab_chat = QWidget()
        chat_lay = QVBoxLayout(tab_chat)
        self.chat_view = QTextBrowser()
        self.chat_view.setOpenLinks(False)
        # Zeilenumbruch an die Fensterbreite anpassen: auch lange Wörter/Pfade umbrechen, kein waagerechter Balken
        self.chat_view.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.chat_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.chat_view.setPlaceholderText(
            "Frag die lokale KI nach einem Kommandozeilen-Befehl, z. B.:\n"
            "  • Wie finde ich alle Dateien über 1 GB in meinem Home-Verzeichnis?\n"
            "  • Befehl, um einen Systemd-Dienst beim Start zu aktivieren\n"
            "  • Wie sehe ich, welcher Prozess Port 8080 belegt?\n\n"
            "Befehle aus den Antworten erscheinen unten als Karten zum Kopieren, Übernehmen oder Ausführen.")
        self.chat_cards_widget = QWidget()
        self.chat_cards_lay = QVBoxLayout(self.chat_cards_widget)
        self.chat_cards_lay.setContentsMargins(0, 0, 0, 0)
        self.chat_cards_lay.addStretch(1)
        chat_scroll = QScrollArea()
        chat_scroll.setWidgetResizable(True)
        chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        chat_scroll.setWidget(self.chat_cards_widget)
        chat_split = QSplitter(Qt.Orientation.Vertical)
        chat_split.addWidget(self.chat_view)
        chat_split.addWidget(chat_scroll)
        chat_split.setStretchFactor(0, 1)    # Antwortfenster bekommt allen freien Platz …
        chat_split.setStretchFactor(1, 0)
        chat_scroll.hide()                   # … der Kartenbereich erscheint erst, wenn die KI Befehle vorschlägt
        self.chat_split, self.chat_scroll = chat_split, chat_scroll
        self.chat_ziel = QLabel()
        gedaempft(self.chat_ziel)
        self.chat_ziel.setToolTip("Chat und Fehleranalyse nutzen dieselbe KI – ändern unter »Einstellungen« (Strg+,).")
        chat_zeile = QHBoxLayout()
        self.chat_edit = QLineEdit()
        self.chat_edit.setPlaceholderText("Frage zu einem Befehl eingeben (Enter zum Senden) …")
        self.chat_edit.returnPressed.connect(self.on_chat_send)
        self.chat_btn = QPushButton("Fragen")
        self.chat_btn.clicked.connect(self.on_chat_send)
        btn_chat_neu = QPushButton("Neuer Chat")
        btn_chat_neu.clicked.connect(self.on_chat_new)
        btn_chat_verlauf = QPushButton("Verlauf …")
        btn_chat_verlauf.setToolTip("Gespeicherte Chats öffnen, exportieren oder löschen")
        btn_chat_verlauf.clicked.connect(self.on_chat_verlauf)
        btn_chat_export = QPushButton("Exportieren …")
        btn_chat_export.setToolTip("Diesen Chat als Markdown-Datei speichern")
        btn_chat_export.clicked.connect(lambda: chat_exportieren(self, self._chat_log))
        chat_zeile.addWidget(self.chat_edit, 1)
        chat_zeile.addWidget(self.chat_btn)
        chat_zeile.addWidget(btn_chat_neu)
        chat_zeile.addWidget(btn_chat_verlauf)
        chat_zeile.addWidget(btn_chat_export)
        # Reihenfolge: Eingabezeile, Hinweis zur genutzten KI, darunter der Antwortverlauf mit den Befehlskarten
        chat_lay.addLayout(chat_zeile)
        chat_lay.addWidget(self.chat_ziel)
        chat_lay.addWidget(chat_split, 1)

        self._chat_ziel_aktualisieren()

        self.tabs.addTab(tab_run, "Befehl ausführen")
        self.tabs.addTab(tab_paste, "Fehlertext einfügen")
        self.tabs.addTab(tab_hist, "Verlauf")
        self.tabs.addTab(tab_chat, "KI-Chat")
        self.tabs.currentChanged.connect(lambda i: self.refresh_history() if i == 2 else None)
        self.tabs.currentChanged.connect(self._tab_gewechselt)

        # Analyse-Bereich
        box = QGroupBox("KI-Analyse")
        box_lay = QVBoxLayout(box)
        self.ursache = QLabel("Noch keine Analyse.")
        self.ursache.setWordWrap(True)
        self.ursache.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box_lay.addWidget(self.ursache)

        self.cards_widget = QWidget()
        self.cards_lay = QVBoxLayout(self.cards_widget)
        self.cards_lay.setContentsMargins(0, 0, 0, 0)
        self.cards_lay.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.cards_widget)
        box_lay.addWidget(scroll, 1)

        # KI-Details: immer sichtbar – zeigt live, was an die KI gesendet wird und was sie antwortet
        details_box = QGroupBox("KI-Details (live)")
        details_lay = QVBoxLayout(details_box)
        self.ki_details = QPlainTextEdit()
        self.ki_details.setReadOnly(True)
        self.ki_details.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.ki_details.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.ki_details.setPlaceholderText(
            "Bei jeder Analyse erscheint hier, was an die KI gesendet wird (Backend, Modell, Nachricht, "
            "System-Prompt) und was sie antwortet (Rohtext, Dauer).")
        details_lay.addWidget(self.ki_details)
        self._ki = {"info": "", "nachricht": "", "antwort": "", "fehler": ""}

        analyse_split = QSplitter(Qt.Orientation.Horizontal)
        analyse_split.addWidget(box)
        analyse_split.addWidget(details_box)
        analyse_split.setSizes([520, 480])

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.tabs)
        splitter.addWidget(analyse_split)
        splitter.setSizes([400, 340])
        self.analyse_split, self.haupt_splitter, self._haupt_groessen = analyse_split, splitter, []
        lay.addWidget(splitter, 1)

        # Statusleiste
        self.busy = Laufbalken()   # kräftiger Balken mit gemächlich laufendem Block (Tempo: Laufbalken.PERIODE_MS)
        self.busy.hide()
        self.aktiv = AktivitaetsAnzeige()          # »⠋ KI analysiert … 7 s« – in allen Tabs sichtbar
        self.aktiv.getickt.connect(self._aktiv_tick)
        self._ursache_anim = None                  # Text der Ursache-Zeile, solange die Analyse läuft (dann mit Punkten)
        self.setStatusBar(Statusleiste(self.aktiv, self.busy, self))   # Anzeige links, Meldung daneben, Laufbalken rechts
        self.statusBar().showMessage(_("Bereit."))

        QShortcut(QKeySequence("Ctrl+,"), self, activated=self.open_settings)
        QShortcut(QKeySequence("F1"), self, activated=self.open_hilfe)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.output.clear)
        QShortcut(QKeySequence("Ctrl+Q"), self, activated=self._beenden)
        self._tray_einrichten()
        anwenden(self)   # statische Texte in die gewählte Sprache bringen (der Quelltext ist deutsch)
        if QApplication.instance() is not None:
            qt_standardtexte(QApplication.instance())

    def sprache_umschalten(self, wert):
        """Stellt die ganze Oberfläche sofort auf die gewählte Sprache um (»auto« = Systemsprache)."""
        self.cfg["sprache"] = wert
        setze_sprache(aufloesen(wert))
        if QApplication.instance() is not None:
            qt_standardtexte(QApplication.instance())
        anwenden(self)
        if self.tray is not None:
            self.tray.setToolTip(_("kifix – KI-Shell-Assistent"))
            anwenden(self._tray_menue)
        self._chat_ziel_aktualisieren()
        self._details_anzeigen()
        self.refresh_history()
        self.on_hist_selected()
        if self._hilfe is not None:
            self._hilfe.neu_laden()

    def _make_formats(self):
        dunkel = bool(self.cfg.get("dunkelmodus", False))
        self.fmt_out = QTextCharFormat()
        self.fmt_err = QTextCharFormat()
        self.fmt_err.setForeground(QColor("#ff6b6b" if dunkel else "#c0392b"))
        self.fmt_hdr = QTextCharFormat()
        self.fmt_hdr.setForeground(QColor("#5dade2" if dunkel else "#1f618d"))
        self.fmt_hdr.setFontWeight(700)
        self.fmt_ok = QTextCharFormat()
        self.fmt_ok.setForeground(QColor("#58d68d" if dunkel else "#1e8449"))
        if not isinstance(getattr(self, "render", None), AnsiRenderer):   # QWidget hat selbst eine Methode »render«
            self.render = AnsiRenderer(self.output, dunkel)
        else:   # beim Umschalten des Designs läuft ggf. gerade ein Befehl: nur die Farbtabelle tauschen
            self.render.palette = ANSI16_DUNKEL if dunkel else ANSI16_HELL
        self._dunkel = dunkel
        self.fmt_chat_du = QTextCharFormat()
        self.fmt_chat_du.setForeground(QColor("#5dade2" if dunkel else "#1f618d"))
        self.fmt_chat_du.setFontWeight(700)
        self.fmt_chat_ki = QTextCharFormat()
        self.fmt_chat_ki.setForeground(QColor("#58d68d" if dunkel else "#1e8449"))
        self.fmt_chat_ki.setFontWeight(700)

    def design_umschalten(self, dunkel):
        """Stellt die ganze Oberfläche sofort auf den hellen bzw. dunklen Blauton um."""
        self.cfg["dunkelmodus"] = bool(dunkel)
        design_anwenden(QApplication.instance(), bool(dunkel))
        self._make_formats()
        self._chat_render()
        if self._hilfe is not None:
            self._hilfe.neu_laden()

    # ---------- Ausgabe

    def _append(self, text, fmt):
        cur = QTextCursor(self.output.document())
        cur.movePosition(QTextCursor.MoveOperation.End)
        cur.insertText(text, fmt)
        sb = self.output.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _ensure_newline(self):
        """Statusmeldungen sollen in einer eigenen Zeile stehen, auch wenn die Ausgabe ohne Zeilenumbruch endete."""
        if self.output.document().lastBlock().length() > 1:
            self._append("\n", self.fmt_out)
            self.render.col = 0

    def _laeuft(self):
        return self.proc is not None or self._pty is not None

    @staticmethod
    def _shell():
        shell = os.environ.get("SHELL") or "/bin/sh"
        if not os.path.exists(shell) or os.path.basename(shell) == "fish":
            shell = "/bin/sh"  # fish-Syntax weicht ab; POSIX-sh ist für die Ausführung sicherer
        return shell

    @staticmethod
    def _clean(text):
        return ANSI.sub("", text).replace("\r\n", "\n").replace("\r", "\n")

    # ---------- Befehl ausführen

    def choose_dir(self):
        pfad = QFileDialog.getExistingDirectory(self, _("Arbeitsverzeichnis wählen"), self.cwd_edit.text())
        if pfad:
            self.cwd_edit.setText(pfad)

    def on_run_clicked(self):
        self.start_command(self.cmd_edit.text(), from_suggestion=False)

    def start_command(self, cmd, from_suggestion, vorschlag_id=None, force_pty=False):
        cmd = cmd.strip()
        if not cmd or self._laeuft():
            return
        cwd = self.cwd_edit.text().strip() or str(Path.home())
        if not Path(cwd).is_dir():
            QMessageBox.warning(self, _("Ordner fehlt"), _("Das Verzeichnis existiert nicht:\n{pfad}", pfad=cwd))
            return

        if from_suggestion and self._last_failed_cmd:
            self._chain.append((self._last_failed_cmd, self._last_rc))
            self._chain = self._chain[-4:]
        elif not from_suggestion:
            self._chain = []

        self._clear_suggestions()
        self.ursache.setText(_("Noch keine Analyse."))

        pty_modus = bool(self.cfg["pty_modus"]) or force_pty
        exec_cmd = cmd
        env = QProcessEnvironment.systemEnvironment()
        env.insert("TERM", "dumb")
        if self.cfg["sudo_askpass"] and self.askpass and not pty_modus:
            env.insert("SUDO_ASKPASS", self.askpass)
            exec_cmd = SUDO_RE.sub("sudo -A", cmd)

        shell = self._shell()

        self._cmd, self._cwd = cmd, cwd
        self._out = self._err = self._raw = ""
        self._cancelled = False
        self._gemischt = pty_modus
        self._fs_angeboten = False
        self._befehl_id = None
        self._vorschlag_id = vorschlag_id
        self.render.reset()
        self._dec_out = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._dec_err = codecs.getincrementaldecoder("utf-8")(errors="replace")

        self._ensure_newline()
        self._append(f"$ {cmd}\n", self.fmt_hdr)
        if exec_cmd != cmd:
            self._append(_("  (sudo wird mit grafischer Passwortabfrage ausgeführt)\n"), self.fmt_hdr)

        if pty_modus:
            self._start_pty(cmd, cwd, shell)
            return

        self.proc = QProcess(self)
        self.proc.setProcessEnvironment(env)
        self.proc.setWorkingDirectory(cwd)
        self.proc.readyReadStandardOutput.connect(self._on_stdout)
        self.proc.readyReadStandardError.connect(self._on_stderr)
        self.proc.finished.connect(self._on_finished)
        self.proc.errorOccurred.connect(self._on_proc_error)

        if self.setsid:  # eigene Prozessgruppe, damit »Abbrechen« auch Kindprozesse trifft
            self.proc.start(self.setsid, [shell, "-c", exec_cmd])
        else:
            self.proc.start(shell, ["-c", exec_cmd])
        self.proc.closeWriteChannel()  # stdin schließen, damit nichts auf Eingaben wartet

        self._set_running(True)
        self.statusBar().showMessage(_("Befehl läuft …"))

    def _set_running(self, running):
        self.btn_run.setEnabled(not running)
        self.cmd_edit.setEnabled(not running)
        self.cwd_edit.setEnabled(not running)
        self.btn_cancel.setEnabled(running)
        self.btn_analyse.setEnabled(not running and bool(self._cmd))
        self.btn_pruefen.setEnabled(not running and bool(self._cmd))
        pty_aktiv = running and self._pty is not None
        for w in (self.eingabe, self.btn_ctrl_c, self.btn_ctrl_d):
            w.setEnabled(pty_aktiv)
        if not running:
            self.eingabe.clear()
            self.eingabe.setEchoMode(QLineEdit.EchoMode.Normal)
            self.cmd_edit.setFocus()
        elif pty_aktiv:
            self.eingabe.setFocus()

    def _on_stdout(self):
        text = self._clean(self._dec_out.decode(bytes(self.proc.readAllStandardOutput())))
        self._out = (self._out + text)[-MAX_KEEP:]
        self._append(text, self.fmt_out)

    def _on_stderr(self):
        text = self._clean(self._dec_err.decode(bytes(self.proc.readAllStandardError())))
        self._err = (self._err + text)[-MAX_KEEP:]
        self._append(text, self.fmt_err)

    def _on_proc_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._append(_("Befehl konnte nicht gestartet werden.\n"), self.fmt_err)
            self.proc = None
            self._set_running(False)
            self.statusBar().showMessage(_("Start fehlgeschlagen."))

    def _on_finished(self, exit_code, exit_status):
        # Reste aus den Puffern lesen
        self._on_stdout()
        self._on_stderr()
        self.proc = None
        self._finish_run(exit_code)

    def _finish_run(self, rc):
        """Gemeinsamer Abschluss für beide Modi: Status anzeigen, in der Datenbank speichern, ggf. analysieren."""
        self._set_running(False)
        self._ensure_newline()

        if self._cancelled:
            self._append(_("— abgebrochen —\n"), self.fmt_hdr)
            self.statusBar().showMessage(_("Abgebrochen."))
            self._last_failed_cmd = None
            return

        if self._gemischt:  # Terminal-Modus: eine gemischte Ausgabe, bereinigt für KI und Datenbank
            self._out, self._err = "", clean_for_ai(self._raw)

        self._befehl_id = self.db.befehl_speichern(
            self._cmd, self._cwd, rc, self._err + ("\n" + self._out if self._out else ""),
            "pty" if self._gemischt else "pipe", bool(self.cfg["ausgabe_speichern"]))
        self.db.vorschlag_ausgefuehrt(self._vorschlag_id, rc)
        self.completer.model().setStringList(self.db.befehle_fuer_vervollstaendigung())

        if not self._gemischt and self._wartet_auf_antwort():
            self._append(_("⚠ Das Programm hat eine Rückfrage gestellt, die ohne Terminal-Modus nicht beantwortet werden "
                           "kann. Es wurde nichts ausgeführt.\n\n"), self.fmt_err)
            self.statusBar().showMessage(_("Rückfrage ohne Antwortmöglichkeit – Befehl nicht ausgeführt."))
            self._last_failed_cmd = None
            cmd, vid = self._cmd, self._vorschlag_id
            if QMessageBox.question(
                    self, _("Rückfrage nicht beantwortbar"),
                    _("Der Befehl stellt eine Rückfrage (z. B. [Y/n]), der Terminal-Modus ist aber ausgeschaltet.\n\n"
                      "Jetzt im Terminal-Modus neu starten?")) == QMessageBox.StandardButton.Yes:
                QTimer.singleShot(0, lambda: self.start_command(cmd, False, vid, force_pty=True))
            return

        if rc == 0:
            self._append(_("✓ Erfolgreich (Exit-Code 0)\n\n"), self.fmt_ok)
            self.statusBar().showMessage(_("✓ Erfolgreich."))
            self._last_failed_cmd, self._last_rc = None, 0
            self._chain = []
            return

        self._append(_("✗ Fehlgeschlagen (Exit-Code {rc})\n\n", rc=rc), self.fmt_err)
        self.statusBar().showMessage(_("✗ Fehlgeschlagen (Exit-Code {rc}).", rc=rc))
        self._last_failed_cmd, self._last_rc = self._cmd, rc
        if self.cfg["auto_analyse"]:
            self.start_analysis(self._cmd, rc, self._out, self._err,
                                gemischt=self._gemischt, befehl_id=self._befehl_id)

    def _wartet_auf_antwort(self):
        """True, wenn die Ausgabe (ohne Terminal-Modus) mit einer Ja/Nein-Rückfrage endet."""
        for teil in (self._out, self._err):
            if RUECKFRAGE_PROMPT.search(clean_for_ai(teil[-300:]).rstrip()):
                return True
        return False

    def cancel(self):
        if self._pty is not None:
            self._cancelled = True
            p = self._pty["proc"]
            self._kill_pid(p.pid, signal.SIGTERM, gruppe=True)
            QTimer.singleShot(2500, lambda q=p: self._force_kill_pty(q))
            return
        if self.proc is None:
            return
        self._cancelled = True
        self._kill(self.proc, signal.SIGTERM)
        QTimer.singleShot(2500, lambda p=self.proc: self._force_kill(p))

    def _force_kill(self, proc):
        if proc is self.proc and proc.state() != QProcess.ProcessState.NotRunning:
            self._kill(proc, signal.SIGKILL)

    def _force_kill_pty(self, proc):
        if self._pty is not None and self._pty["proc"] is proc and proc.poll() is None:
            self._kill_pid(proc.pid, signal.SIGKILL, gruppe=True)

    def _kill(self, proc, sig):
        self._kill_pid(int(proc.processId()), sig, gruppe=bool(self.setsid))

    @staticmethod
    def _kill_pid(pid, sig, gruppe):
        if pid <= 0:
            return
        try:
            if gruppe:
                os.killpg(pid, sig)  # eigene Prozessgruppe (setsid): trifft auch Kindprozesse
            else:
                os.kill(pid, sig)
        except OSError:
            pass

    # ---------- Terminal-Modus (PTY)

    def _set_winsize(self, fd):
        """Teilt dem Programm die Terminalgröße mit (Spalten/Zeilen passend zum Ausgabefeld)."""
        fm = self.output.fontMetrics()
        spalten = max(40, min(300, self.output.viewport().width() // max(1, fm.horizontalAdvance("M"))))
        zeilen = max(10, self.output.viewport().height() // max(1, fm.lineSpacing()))
        try:
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", zeilen, spalten, 0, 0))
        except OSError:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._pty is not None:
            self._set_winsize(self._pty["master"])

    def _start_pty(self, cmd, cwd, shell):
        try:
            master, slave = pty.openpty()
        except OSError as e:
            self._append(_("Pseudo-Terminal konnte nicht angelegt werden: {fehler}\n", fehler=e), self.fmt_err)
            return
        self._set_winsize(slave)
        env = dict(os.environ)
        env["TERM"] = "xterm-256color"
        argv, opts = [shell, "-c", cmd], {}
        if self.setsid:
            argv = [self.setsid, "-c"] + argv  # -c: das PTY wird zum steuernden Terminal (nötig für sudo)
        else:
            opts["start_new_session"] = True
        try:
            proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, cwd=cwd, env=env,
                                    close_fds=True, **opts)
        except OSError as e:
            os.close(master)
            os.close(slave)
            self._append(_("Befehl konnte nicht gestartet werden: {fehler}\n", fehler=e), self.fmt_err)
            self.statusBar().showMessage(_("Start fehlgeschlagen."))
            return
        os.close(slave)
        os.set_blocking(master, False)

        notifier = QSocketNotifier(master, QSocketNotifier.Type.Read, self)
        notifier.activated.connect(self._pty_read)
        timer = QTimer(self)
        timer.setInterval(120)
        timer.timeout.connect(self._pty_tick)
        timer.start()
        self._pty = {"proc": proc, "master": master, "notifier": notifier, "timer": timer}

        self._set_running(True)
        self.statusBar().showMessage(_("Befehl läuft (Terminal-Modus) …"))

    def _pty_read(self, *__):
        if self._pty is None:
            return
        try:
            data = os.read(self._pty["master"], 65536)
        except BlockingIOError:
            return
        except OSError:  # EIO: alle Enden des PTY sind geschlossen
            data = b""
        if not data:
            self._pty["notifier"].setEnabled(False)
            return
        self._pty_feed(data)

    def _pty_feed(self, data):
        text = self._dec_out.decode(data)
        self._raw = (self._raw + text)[-MAX_KEEP:]
        sb = self.output.verticalScrollBar()
        unten = sb.value() >= sb.maximum() - 4
        self.render.feed(text)
        if unten:
            sb.setValue(sb.maximum())
        # Passwortabfrage erkennen: Eingabe verdecken
        ende = clean_for_ai(self._raw[-300:])
        self.eingabe.setEchoMode(
            QLineEdit.EchoMode.Password if PASSWORT_PROMPT.search(ende) else QLineEdit.EchoMode.Normal)
        if self.render.fullscreen and not self._fs_angeboten:
            self._fs_angeboten = True
            QTimer.singleShot(0, self._offer_terminal)

    def _pty_tick(self):
        """Prüft regelmäßig, ob der Befehl beendet ist (das PTY bleibt offen, solange Kindprozesse leben)."""
        p = self._pty
        if p is None:
            return
        rc = p["proc"].poll()
        if rc is None:
            return
        for __ in range(200):  # Restausgabe einsammeln
            try:
                data = os.read(p["master"], 65536)
            except OSError:
                break
            if not data:
                break
            self._pty_feed(data)
        self._pty_cleanup()
        self._finish_run(128 - rc if rc < 0 else rc)

    def _pty_cleanup(self):
        p, self._pty = self._pty, None
        if p is None:
            return
        p["timer"].stop()
        p["notifier"].setEnabled(False)
        p["timer"].deleteLater()
        p["notifier"].deleteLater()
        try:
            os.close(p["master"])
        except OSError:
            pass

    def _pty_send(self, daten):
        if self._pty is None:
            return
        try:
            os.write(self._pty["master"], daten)
        except OSError:
            pass

    def on_eingabe(self):
        if self._pty is None:
            return
        text = self.eingabe.text()
        self.eingabe.clear()
        self.eingabe.setEchoMode(QLineEdit.EchoMode.Normal)
        self._pty_send((text + "\n").encode("utf-8"))

    def _offer_terminal(self):
        if self._pty is None:
            return
        antwort = QMessageBox.question(
            self, _("Terminal nötig"),
            _("Dieses Programm braucht ein echtes Terminal (Vollbild-Anwendung).\n\n"
              "Hier beenden und in einem Terminal-Fenster öffnen?"))
        if antwort == QMessageBox.StandardButton.Yes:
            cmd = self._cmd
            self.cancel()
            self.open_terminal(cmd)

    def open_terminal(self, cmd=None):
        cmd = (cmd or self.cmd_edit.text()).strip()
        if not cmd:
            return
        cwd = self.cwd_edit.text().strip() or str(Path.home())
        for name, optionen in TERMINALS:
            pfad = shutil.which(name)
            if pfad:
                try:
                    subprocess.Popen([pfad] + optionen + [self._shell(), "-c", cmd], cwd=cwd,
                                     start_new_session=True, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError as e:
                    QMessageBox.warning(self, _("Terminal"), _("Start fehlgeschlagen: {fehler}", fehler=e))
                return
        QMessageBox.information(self, _("Terminal"), _("Kein Terminal-Programm gefunden (konsole, xterm …)."))

    # ---------- KI-Analyse

    def on_analyse_clicked(self):
        if self._cmd:
            # Bei Exit-Code 0 gibt es nichts zu »reparieren«: dann wird die Ausgabe geprüft statt ein Fehler gesucht
            self.start_analysis(self._cmd, self._last_rc, self._out, self._err,
                                gemischt=self._gemischt, befehl_id=self._befehl_id,
                                pruefen=self._last_rc == 0, frage=self.frage_edit.text() if self._last_rc == 0 else "")

    def on_pruefen_clicked(self):
        """Ausgabe des letzten Befehls erklären und auf Auffälligkeiten prüfen – auch ohne Fehlermeldung."""
        if self._cmd and not self._laeuft() and self.btn_pruefen.isEnabled():
            self.start_analysis(self._cmd, self._last_rc, self._out, self._err,
                                gemischt=self._gemischt, befehl_id=self._befehl_id,
                                pruefen=True, frage=self.frage_edit.text())

    def on_paste_analyse(self, pruefen=False):
        text = self.paste_text.toPlainText()
        if not text.strip():
            QMessageBox.information(self, _("Kein Text"), _("Bitte zuerst eine Fehlermeldung bzw. Ausgabe einfügen."))
            return
        cmd = self.paste_cmd.text().strip() or None
        text = clean_for_ai(text)
        befehl_id = self.db.befehl_speichern(cmd or "", os.getcwd(), None, text, "eingefügt",
                                             bool(self.cfg["ausgabe_speichern"]))
        self.start_analysis(cmd, None, "", text, cwd=os.getcwd(), attempts=[], befehl_id=befehl_id,
                            pruefen=pruefen, frage=self.paste_frage.text() if pruefen else "")

    def start_analysis(self, cmd, rc, out, err, cwd=None, attempts=None, gemischt=False, befehl_id=None,
                       pruefen=False, frage=""):
        """KI-Analyse starten. ``pruefen=True``: Ausgabe erklären/prüfen (auch ohne Fehler), ``frage``: Frage dazu."""
        if self._thread is not None and self._thread.isRunning():
            return
        self._pruef_modus = pruefen
        kontext, self._hist_treffer = "", 0
        if self.cfg["historie_nutzen"] and not pruefen:   # »geholfene Fixes« passen nicht zu einer Ausgabe ohne Fehler
            kontext, self._hist_treffer = self.db.kontext_fuer_ki(cmd, err or out, befehl_id)
        self._analyse_befehl_id = befehl_id
        msg = build_user_message(
            cmd, rc, out, err, int(self.cfg["max_zeichen"]),
            cwd or self._cwd, [] if pruefen else (self._chain if attempts is None else attempts), gemischt, kontext,
            frage=frage)
        self._job_id += 1
        self._clear_suggestions()
        hinweis = _(" (Historie: {n} Treffer)", n=self._hist_treffer) if self._hist_treffer else ""
        self._ursache_anim = (_("🤖 KI prüft die Ausgabe") if pruefen else _("🤖 KI analysiert die Fehlermeldung")) + hinweis
        self.ursache.setText(self._ursache_anim + " " + punkte(0))
        self.busy.show()
        self.btn_analyse.setEnabled(False)
        self.btn_pruefen.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.aktiv.start("analyse", _("KI prüft die Ausgabe") if pruefen else _("KI analysiert"))
        self.statusBar().clearMessage()

        hist_text = _("{n} Treffer", n=self._hist_treffer) if self._hist_treffer else \
            (_("keine Treffer") if self.cfg["historie_nutzen"] else _("aus (in den Einstellungen abgeschaltet)"))
        modus_text = _("Ausgabe prüfen (ohne Fehlerannahme)") if pruefen else _("Fehleranalyse")
        self._ki = {
            "info": _("{ziel}\nModus: {modus}\nHistorie: {historie}\nNachrichtenlänge: {n} Zeichen\nStatus: wartet auf Antwort …",
                      ziel=ki_ziel_text(self.cfg), modus=modus_text, historie=hist_text, n=len(msg)),
            "nachricht": msg, "antwort": "", "fehler": "",
        }
        self._details_anzeigen()

        self._thread = AnalyseThread(self._job_id, json.loads(json.dumps(self.cfg)), msg, self,
                                     programm=programm_von(cmd or ""), befehl=cmd or "", fehler=err or out or "",
                                     pruefen=pruefen, frage=frage)
        self._thread.nachricht.connect(self._on_analysis_nachricht)
        self._thread.antwort.connect(self._on_analysis_answer)
        self._thread.hinweis.connect(self._on_analysis_hinweis)
        self._thread.done.connect(self._on_analysis_done)
        self._thread.failed.connect(self._on_analysis_failed)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _details_anzeigen(self, scroll_zu=None):
        """Baut den KI-Details-Text aus dem aktuellen Zustand neu auf."""
        abschnitte = [
            ("info", _("ANFRAGE"), self._ki["info"]),
            ("nachricht", _("NACHRICHT AN DIE KI (bereits von Passwörtern/Tokens bereinigt)"), self._ki["nachricht"]),
            ("antwort", _("ANTWORT DER KI (Rohtext, vor dem Auswerten)"), self._ki["antwort"]),
            ("fehler", _("FEHLER"), self._ki["fehler"]),
            ("system", _("SYSTEM-PROMPT (bei jeder Analyse gleich)"),
             ki_prompt(PRUEF_PROMPT if self._pruef_modus else SYSTEM_PROMPT).strip()),
        ]
        text, marken = "", {}
        for key, titel, inhalt in abschnitte:
            if not inhalt:
                continue
            text += ("\n\n" if text else "") + f"━━ {titel} ━━\n"
            start = len(text)
            text += inhalt
            marken[key] = (start, len(text))
        self.ki_details.setPlainText(text)
        if scroll_zu in marken:
            start, ende = marken[scroll_zu]
            cur = self.ki_details.textCursor()
            cur.setPosition(ende)
            self.ki_details.setTextCursor(cur)
            self.ki_details.ensureCursorVisible()
            cur.setPosition(max(start - 1, 0))
            self.ki_details.setTextCursor(cur)
            self.ki_details.ensureCursorVisible()
        else:
            self.ki_details.verticalScrollBar().setValue(0)

    def _aktiv_tick(self, frame):
        """Animierte Punkte hinter der Ursache-Zeile, solange die Analyse läuft."""
        if self._ursache_anim is not None:
            self.ursache.setText(self._ursache_anim + " " + punkte(frame))

    def _busy_pruefen(self, analyse=True):
        """Laufbalken nur anzeigen, solange Analyse, Chat oder Ollama-Update arbeiten (``analyse=False``: der
        Analyse-Thread gilt als beendet)."""
        threads = (self._thread if analyse else None, self._chat_thread, self._update_thread)
        self.busy.setVisible(any(t is not None and t.isRunning() for t in threads))

    def on_stop_analyse(self):
        """Bricht die laufende KI-Analyse ab: Anfrage beenden, Ergebnis verwerfen, Oberfläche sofort freigeben."""
        t = self._thread
        if t is None or not t.isRunning():
            return
        self._job_id += 1   # späte Signale des Threads werden dadurch ignoriert
        t.abbrechen()
        self.btn_stop.setEnabled(False)
        if self._ursache_anim is not None:
            self._ursache_anim = None
            self.ursache.setText(_("Analyse abgebrochen."))
            self.aktiv.ende("analyse", _("Analyse abgebrochen"), "abbruch")
        self.statusBar().showMessage(_("Analyse abgebrochen."), 5000)

    def _on_thread_finished(self):
        self.btn_stop.setEnabled(False)
        if self._ursache_anim is not None:    # Thread ohne Ergebnis beendet (z. B. abgebrochen)
            self._ursache_anim = None
            self.aktiv.ende("analyse", _("Analyse abgebrochen"), "abbruch")
        self._busy_pruefen(analyse=False)
        self.btn_analyse.setEnabled(not self._laeuft() and bool(self._cmd))
        self.btn_pruefen.setEnabled(not self._laeuft() and bool(self._cmd))
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None

    def _on_analysis_nachricht(self, job_id, msg):
        if job_id != self._job_id:
            return
        self._ki["nachricht"] = msg
        muster = re.escape(_("Nachrichtenlänge: {n} Zeichen")).replace(r"\{n\}", r"\d+")
        self._ki["info"] = re.sub(muster, lambda _m: _("Nachrichtenlänge: {n} Zeichen (inkl. man-Referenz)", n=len(msg)),
                                  self._ki["info"])
        self._details_anzeigen()

    def _on_analysis_hinweis(self, job_id, text):
        if job_id != self._job_id:
            return
        self._ki["info"] += _("\nHinweis: {text}", text=text)
        self._details_anzeigen()
        self.statusBar().showMessage(text, 15000)

    def _on_analysis_answer(self, job_id, roh, sekunden):
        if job_id != self._job_id:
            return
        self._ki["info"] = self._ki["info"].replace(
            _("Status: wartet auf Antwort …"),
            _("Status: Antwort erhalten nach {sek} s ({n} Zeichen)", sek=f"{sekunden:.1f}", n=len(roh)))
        self._ki["antwort"] = roh.strip() or _("(leere Antwort)")
        self._details_anzeigen("antwort")

    def _on_analysis_failed(self, job_id, fehler):
        if job_id != self._job_id:
            return
        self._ki["info"] = self._ki["info"].replace(_("Status: wartet auf Antwort …"), _("Status: fehlgeschlagen"))
        self._ki["fehler"] = fehler
        self._details_anzeigen("fehler")
        self._ursache_anim = None
        self.ursache.setText(f"<span style='color:#c0392b'>{_('Analyse fehlgeschlagen:')}</span> {escape(fehler)}")
        self.aktiv.ende("analyse", _("Analyse fehlgeschlagen"), "fehler")
        self.statusBar().showMessage(_("Analyse fehlgeschlagen."))

    def _on_analysis_done(self, job_id, erklaerung, befehle):
        if job_id != self._job_id:
            return
        self._ursache_anim = None
        titel = _("Ergebnis") if self._pruef_modus else _("Ursache")
        self.ursache.setText(f"<b>{titel}:</b> {escape(erklaerung)}" if erklaerung else _("Keine Erklärung erhalten."))
        self.aktiv.ende("analyse", _("Analyse beendet"))
        ids = self.db.analyse_speichern(self._analyse_befehl_id, erklaerung, befehle)
        hinweis = _(" (Historie: {n} Treffer)", n=self._hist_treffer) if self._hist_treffer else ""
        if not befehle:
            self.statusBar().showMessage(
                (_("Prüfung fertig – kein Befehlsvorschlag.") if self._pruef_modus
                 else _("Analyse fertig – kein Befehlsvorschlag.")) + hinweis)
            return
        for i, eintrag in enumerate(befehle, 1):
            eintrag["id"] = ids[i - 1] if i - 1 < len(ids) else -1
            eintrag["bewaehrt"] = self.db.fix_bewaehrt(eintrag["befehl"])
            card = SuggestionCard(i, eintrag)
            card.run_requested.connect(self.on_suggestion_run)
            card.use_requested.connect(self.on_suggestion_use)
            self.cards_lay.insertWidget(self.cards_lay.count() - 1, card)
        self.statusBar().showMessage(_("Bereit.") + hinweis)

    def _clear_suggestions(self):
        while self.cards_lay.count() > 1:
            item = self.cards_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def on_suggestion_use(self, cmd):
        self.tabs.setCurrentIndex(0)
        self.cmd_edit.setText(cmd)
        self.cmd_edit.setFocus()

    def on_suggestion_run(self, cmd, riskant, vorschlag_id):
        if self._laeuft():
            QMessageBox.information(self, _("Läuft bereits"), _("Es läuft gerade ein Befehl."))
            return
        if riskant:
            antwort = QMessageBox.warning(
                self, _("Riskanter Befehl"),
                _("Dieser Befehl kann Daten oder das System verändern:\n\n{cmd}\n\nWirklich ausführen?", cmd=cmd),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if antwort != QMessageBox.StandardButton.Yes:
                return
        self.tabs.setCurrentIndex(0)
        self.cmd_edit.setText(cmd)
        self.start_command(cmd, from_suggestion=True, vorschlag_id=vorschlag_id if vorschlag_id >= 0 else None)

    # ---------- Lokale KI beim Start prüfen / installieren

    def start_setup(self):
        if not self.cfg.get("auto_setup", True) or not braucht_lokale_ki(self.cfg):
            return
        if lokale_ki_bereit(self.cfg):
            if self.cfg.get("ollama_update_check", False):
                self.ollama_update_pruefen_gui(manuell=False)  # nur fragen, nie automatisch laden
            return
        dlg = SetupDialog(self.cfg, self)
        dlg.exec()
        self.statusBar().showMessage(_("Lokale KI bereit.") if dlg.ok
                                     else _("Lokale KI nicht eingerichtet – siehe Einstellungen."))

    def ollama_update_pruefen_gui(self, manuell=False):
        """Fragt im Hintergrund nach der neuesten Ollama-Version. Geladen wird erst nach Bestätigung."""
        busy = [t for t in (self._update_check_thread, self._update_thread) if t is not None and t.isRunning()]
        if busy:
            if manuell:
                QMessageBox.information(self, _("Ollama-Update"), _("Es läuft bereits eine Prüfung oder ein Update."))
            return
        self.statusBar().showMessage(_("Prüfe auf neue Ollama-Version …"))
        self._update_check_thread = UpdateCheckThread(self)
        self._update_check_thread.fertig.connect(lambda info: self._on_update_check_fertig(info, manuell))
        self._update_check_thread.finished.connect(self._update_check_thread.deleteLater)
        self._update_check_thread.start()

    def _on_update_check_fertig(self, info, manuell):
        self._update_check_thread = None
        self.statusBar().showMessage(_("Bereit."))
        if "fehler" in info:
            if manuell:
                QMessageBox.warning(self, _("Ollama-Update"), _("Prüfung fehlgeschlagen: {fehler}", fehler=info['fehler']))
            return
        if not info["binary"]:
            if manuell:
                QMessageBox.information(
                    self, _("Ollama-Update"),
                    _("Ollama ist nicht installiert. Die Installation startet über\n"
                      "Einstellungen → »Lokale KI jetzt prüfen / installieren …«."))
            return
        aktuell, neueste = info["aktuell"], info["neueste"]
        if aktuell is None or neueste is None:
            if manuell:
                QMessageBox.information(self, _("Ollama-Update"),
                                        _("Die Version konnte nicht ermittelt werden (offline?). Bitte später erneut versuchen."))
            return
        if neueste <= aktuell:
            if manuell:
                QMessageBox.information(self, _("Ollama-Update"),
                                        _("Ollama ist aktuell (Version {version}).", version=ollama_version_text(aktuell)))
            else:
                self.statusBar().showMessage(_("Ollama ist aktuell ({version}).", version=ollama_version_text(aktuell)), 5000)
            return
        alt, neu = ollama_version_text(aktuell), ollama_version_text(neueste)
        system = not info["eigen"]
        if system:
            frage = _("Neue Ollama-Version {neu} verfügbar (installiert: {alt}).\n\n"
                      "Die Installation liegt systemweit ({binary}). Das Update läuft mit "
                      "Administratorrechten über pkexec:\n\n{befehl}\n\nJetzt herunterladen und installieren?",
                      neu=neu, alt=alt, binary=info['binary'], befehl=OLLAMA_INSTALL_CMD)
        else:
            frage = _("Neue Ollama-Version {neu} verfügbar (installiert: {alt}).\n\n"
                      "Jetzt herunterladen und in die kifix-Installation integrieren?", neu=neu, alt=alt)
        antwort = QMessageBox.question(self, _("Neue Ollama-Version"), frage,
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                       QMessageBox.StandardButton.No)
        if antwort != QMessageBox.StandardButton.Yes:
            self.statusBar().showMessage(_("Ollama-Update übersprungen."), 5000)
            return
        self.start_ollama_update(system)

    def start_ollama_update(self, system=False):
        """Lädt die neue Ollama-Version – nur aufgerufen, nachdem der Nutzer bestätigt hat."""
        self.busy.show()
        self._update_thread = UpdateThread(json.loads(json.dumps(self.cfg)), system, self)
        self._update_thread.fortschritt.connect(lambda _p, text: self.statusBar().showMessage(text))
        self._update_thread.fertig.connect(self._on_update_fertig)
        self._update_thread.finished.connect(self._update_thread.deleteLater)
        self._update_thread.start()

    def _on_update_fertig(self, ok, text):
        self._update_thread = None
        self._busy_pruefen()
        if ok:
            self.statusBar().showMessage(text, 10000)
        else:
            self.statusBar().showMessage(_("Ollama-Update fehlgeschlagen."), 15000)
            QMessageBox.warning(self, _("Ollama-Update fehlgeschlagen"), text)

    # ---------- KI-Chat

    def _chat_render(self):
        """Zeichnet den Chat neu (Codeblöcke als Kästen); bleibt unten, wenn man unten war."""
        sb = self.chat_view.verticalScrollBar()
        unten = sb.value() >= sb.maximum() - 4
        self.chat_view.setHtml(chat_zu_html(self._chat_log, getattr(self, "_dunkel", False)))
        if unten:
            sb.setValue(sb.maximum())

    def _chat_log_add(self, wer, text):
        self._chat_log.append({"wer": wer, "text": text})
        self._chat_timer.start()

    def _chat_ziel_aktualisieren(self):
        self.chat_ziel.setText(chat_ziel_text(self.cfg))

    def _analyse_bereich_anzeigen(self, sichtbar):
        """Blendet KI-Analyse und KI-Details ein oder aus (in »Verlauf« und »KI-Chat« gehören sie nicht dazu)."""
        if sichtbar == (not self.analyse_split.isHidden()):
            return
        if sichtbar:
            self.analyse_split.show()
            if len(self._haupt_groessen) == 2 and all(g > 0 for g in self._haupt_groessen):
                self.haupt_splitter.setSizes(self._haupt_groessen)
        else:
            self._haupt_groessen = self.haupt_splitter.sizes()
            self.analyse_split.hide()

    def _tab_gewechselt(self, index):
        self._analyse_bereich_anzeigen(index not in (2, 3))   # 2 = Verlauf, 3 = KI-Chat
        if index == 2:
            self.refresh_history()
        elif index == 3:
            self.chat_edit.setFocus()
            self._chat_vorwaermen()

    def _chat_vorwaermen(self):
        """Lädt das lokale Modell vor, damit die erste Chat-Antwort nicht erst Ladezeit abwartet."""
        c = self.cfg
        try:
            backend, __ = waehle_backend(c)
        except RuntimeError:
            return
        if backend != "ollama" or (self._warm_thread is not None and self._warm_thread.isRunning()):
            return
        modell = c["ollama"]["model"]
        dauer = keep_alive_sekunden(c["ollama"].get("keep_alive"))
        zuletzt = self._warm.get(modell)
        if zuletzt is not None and (dauer is None or time.monotonic() - zuletzt < dauer * 0.8):
            return
        self.statusBar().showMessage(_("Lade lokales Modell {modell} vor …", modell=modell))
        self._warm_thread = WarmThread(c, self)
        self._warm_thread.fertig.connect(self._on_warm_fertig)
        self._warm_thread.finished.connect(self._warm_thread.deleteLater)
        self._warm_thread.start()

    def _on_warm_fertig(self, modell, ok):
        self._warm_thread = None
        if ok:
            self._warm[modell] = time.monotonic()
            self.statusBar().showMessage(_("Lokales Modell {modell} ist geladen.", modell=modell), 6000)
        else:
            self.statusBar().showMessage(_("Bereit."))

    def _chat_clear_cards(self):
        while self.chat_cards_lay.count() > 1:
            item = self.chat_cards_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.chat_scroll.hide()   # ohne Karten nimmt das Antwortfenster die ganze Fläche

    def on_chat_new(self):
        th = self._chat_thread
        if th is not None and th.isRunning():
            th.token.disconnect()
            th.fertig.disconnect()
            th.hinweis.disconnect()
            th.requestInterruption()
            th.wait(1500)
        self._chat_thread = None
        self.chat_btn.setText(_("Fragen"))
        self.aktiv.ende("chat", _("Chat fehlgeschlagen") if not ok else _("Antwort gestoppt") if abgebrochen
                        else _("Antwort fertig"), "fehler" if not ok else "abbruch" if abgebrochen else "ok")
        self._busy_pruefen()
        self._chat_msgs = []
        self._chat_antwort = ""
        self._chat_log = []
        self._chat_id = None
        self._chat_render()
        self._chat_clear_cards()
        self.chat_edit.setFocus()

    def _chat_sichern(self):
        """Speichert den laufenden Chat (Verlauf für die KI + Anzeige) in der Datenbank."""
        if not self.cfg.get("chat_speichern", True) or not self._chat_msgs:
            return
        titel = " ".join(self._chat_msgs[0]["content"].split())[:70]
        inhalt = json.dumps({"msgs": self._chat_msgs,
                             "log": [e for e in self._chat_log if e["wer"] in ("du", "ki", "info")]},
                            ensure_ascii=False)
        self._chat_id = self.db.chat_speichern(self._chat_id, titel, inhalt)

    def on_chat_verlauf(self):
        dlg = ChatVerlaufDialog(self.db, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.gewaehlt is not None:
            self._chat_oeffnen(dlg.gewaehlt)

    def _chat_oeffnen(self, chat_id):
        d = self.db.chat_laden(chat_id)
        if not d:
            return
        try:
            inhalt = json.loads(d["inhalt"])
        except ValueError:
            inhalt = {}
        self.on_chat_new()
        self._chat_msgs = [m for m in inhalt.get("msgs", []) if isinstance(m, dict)
                           and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
        self._chat_log = [e for e in inhalt.get("log", []) if isinstance(e, dict)
                          and e.get("wer") in ("du", "ki", "info") and isinstance(e.get("text"), str)]
        self._chat_id = chat_id
        self._chat_render()
        self.tabs.setCurrentIndex(3)
        self.chat_edit.setFocus()

    def on_chat_send(self):
        if self._chat_thread is not None and self._chat_thread.isRunning():
            self._chat_thread.requestInterruption()   # Knopf heißt während der Antwort »Stopp«
            return
        frage = self.chat_edit.text().strip()
        if not frage:
            return
        self.chat_edit.clear()
        self._chat_clear_cards()
        self._chat_ziel_aktualisieren()
        self._chat_msgs.append({"role": "user", "content": frage})
        self._chat_log_add("du", frage)
        # Programme der letzten KI-Antwort: Rückfragen (»und nur im aktuellen Ordner?«) bekommen deren Optionen
        vorherige = []
        for m in reversed(self._chat_msgs[:-1]):
            if m["role"] == "assistant":
                vorherige = [programm_von(c) for c in befehle_aus_antwort(m["content"])]
                break
        vorherige = [v for v in dict.fromkeys(vorherige) if v]
        system_text = ki_prompt(CHAT_PROMPT) + "\nSysteminfos: " + system_info()
        if self.cfg["historie_nutzen"]:
            hist, n = self.db.chat_kontext(frage, list(dict.fromkeys(befehle_in_text(frage) + vorherige)))
            if hist:
                system_text += "\n\n" + redact(hist)
                self._chat_log_add("info", _("Kontext: {n} bewährte Befehle aus deiner Historie mitgeschickt", n=n))
        self._chat_log_add("ki", "")
        self._chat_antwort = ""
        system = {"role": "system", "content": system_text}
        nachrichten = [system] + self._chat_msgs[-CHAT_VERLAUF_MAX:]
        self.chat_btn.setText(_("Stopp"))
        self.aktiv.start("chat", _("KI antwortet"))
        self.busy.show()
        self.statusBar().clearMessage()
        self._chat_thread = ChatThread(json.loads(json.dumps(self.cfg)), nachrichten, self,
                                       frage=frage, vorherige=vorherige)
        self._chat_thread.token.connect(self._on_chat_token)
        self._chat_thread.hinweis.connect(self._on_chat_hinweis)
        self._chat_thread.fertig.connect(self._on_chat_fertig)
        self._chat_thread.finished.connect(self._chat_thread.deleteLater)
        self._chat_thread.start()

    def _on_chat_token(self, text):
        self._chat_antwort += text
        if self._chat_log and self._chat_log[-1]["wer"] == "ki":
            self._chat_log[-1]["text"] = self._chat_antwort
        self._chat_timer.start()

    def _on_chat_hinweis(self, text):
        # Hinweis (z. B. Wechsel auf die lokale KI) vor der noch leeren KI-Antwort einfügen
        if self._chat_log and self._chat_log[-1]["wer"] == "ki" and not self._chat_log[-1]["text"]:
            self._chat_log.insert(len(self._chat_log) - 1, {"wer": "info", "text": text})
        else:
            self._chat_log.append({"wer": "info", "text": text})
        self._chat_timer.start()
        self.statusBar().showMessage(text, 15000)

    def _on_chat_fertig(self, ok, fehler):
        abgebrochen = ok and self._chat_thread is not None and self._chat_thread.isInterruptionRequested()
        self._chat_thread = None
        self.chat_btn.setText(_("Fragen"))
        if self._chat_log and self._chat_log[-1]["wer"] == "ki" and not self._chat_log[-1]["text"]:
            self._chat_log.pop()   # leere KI-Zeile entfernen
        if not ok:
            self._chat_log_add("fehler", fehler)
            if not self._chat_antwort and self._chat_msgs and self._chat_msgs[-1]["role"] == "user":
                self._chat_msgs.pop()   # Frage wurde nicht beantwortet – Verlauf bleibt konsistent
            self.statusBar().showMessage(_("Chat fehlgeschlagen."))
            self._chat_render()
            return
        if abgebrochen:
            self._chat_log_add("info", _("[gestoppt]"))
        if self._chat_antwort.strip():
            self._chat_msgs.append({"role": "assistant", "content": self._chat_antwort})
        elif self._chat_msgs and self._chat_msgs[-1]["role"] == "user":
            self._chat_msgs.pop()
        self._chat_sichern()
        self._chat_render()
        for i, cmd in enumerate(befehle_aus_antwort(self._chat_antwort), 1):
            eintrag = {"befehl": cmd, "beschreibung": "", "riskant": bool(RISKANT.search(cmd)), "id": -1,
                       "bewaehrt": self.db.fix_bewaehrt(cmd)}
            card = SuggestionCard(i, eintrag)
            card.run_requested.connect(self.on_suggestion_run)
            card.use_requested.connect(self.on_suggestion_use)
            self.chat_cards_lay.insertWidget(self.chat_cards_lay.count() - 1, card)
        if self.chat_cards_lay.count() > 1 and self.chat_scroll.isHidden():
            self.chat_scroll.show()
            self.chat_split.setSizes([700, 140])   # Karten unten, der Rest bleibt für die Antwort
        self.statusBar().showMessage(_("Bereit."))

    # ---------- Einzelinstanz: Nachrichten anderer kifix-Aufrufe (Shell, Tastenkürzel)

    def ipc_verbindung(self, server):
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            sock.readyRead.connect(lambda sk=sock: self._ipc_lesen(sk))
            sock.disconnected.connect(sock.deleteLater)

    def _ipc_lesen(self, sock):
        puffer = self._ipc_puffer.get(id(sock), b"") + bytes(sock.readAll())
        if len(puffer) > 2_000_000:
            self._ipc_puffer.pop(id(sock), None)
            sock.disconnectFromServer()
            return
        if b"\n" not in puffer:
            self._ipc_puffer[id(sock)] = puffer
            return
        self._ipc_puffer.pop(id(sock), None)
        try:
            daten = json.loads(puffer.split(b"\n", 1)[0].decode("utf-8", errors="replace"))
        except ValueError:
            daten = None
        sock.write(b"ok\n" if isinstance(daten, dict) else b"fehler\n")
        sock.flush()
        sock.disconnectFromServer()
        if isinstance(daten, dict):
            QTimer.singleShot(0, lambda: self.ipc_empfangen(daten))

    def _nach_vorne(self):
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        handle = self.windowHandle()
        if handle is not None:
            handle.requestActivate()

    def ipc_empfangen(self, d):
        """Verarbeitet eine Nachricht eines anderen kifix-Aufrufs. Empfangene Befehle werden NIE ausgeführt,
        nur in die Eingabe übernommen bzw. analysiert."""
        aktion = d.get("aktion")
        self._nach_vorne()
        if aktion == "chat":
            self.tabs.setCurrentIndex(3)
            self.chat_edit.setFocus()
            return
        if aktion == "einfuegen":
            self.paste_text.setPlainText(self._clean(str(d.get("fehler", ""))[:200_000]))
            self.tabs.setCurrentIndex(1)
            return
        if aktion != "befehl":
            return
        befehl = str(d.get("befehl") or "")[:4000].strip()
        rc = d.get("rc") if isinstance(d.get("rc"), int) and not isinstance(d.get("rc"), bool) else None
        cwd = d.get("cwd") if isinstance(d.get("cwd"), str) and os.path.isdir(d.get("cwd", "")) else None
        fehler = str(d.get("fehler") or "")[:200_000]
        pruefen = d.get("pruefen") is True
        if fehler.strip() or (pruefen and befehl):   # »Ausgabe prüfen« auch bei Befehlen ohne jede Ausgabe
            frage = str(d.get("frage") or "")[:1000]
            self.analysiere_extern(befehl, rc, cwd, fehler, pruefen=pruefen, frage=frage)
            return
        self.tabs.setCurrentIndex(0)
        if befehl:
            self.cmd_edit.setText(befehl)
        if cwd:
            self.cwd_edit.setText(cwd)
        self.cmd_edit.setFocus()
        if befehl:
            self.statusBar().showMessage(
                _("Befehl aus dem Terminal übernommen") + (_(" (Exit-Code {rc})", rc=rc) if rc is not None else "")
                + _(" – Enter führt ihn aus und analysiert den Fehler."))

    def analysiere_extern(self, cmd, rc, cwd, fehler, pruefen=False, frage=""):
        """Ausgabe aus dem Terminal wie einen gelaufenen Befehl analysieren: Fehlerausgabe (fxr) oder, mit
        ``pruefen=True`` (fxa), die gesamte Ausgabe – auch bei Exit-Code 0."""
        if self.proc is not None or self._pty is not None:
            self.statusBar().showMessage(_("kifix führt gerade einen Befehl aus – bitte kurz warten."), 8000)
            return
        text = clean_for_ai(fehler)
        if pruefen and not text.strip():
            text = _("(keine Ausgabe)")
        self.tabs.setCurrentIndex(0)
        self.cmd_edit.setText(cmd)
        if cwd:
            self.cwd_edit.setText(cwd)
        self._cmd, self._cwd, self._last_rc = cmd, cwd or self._cwd, rc
        self._out, self._err, self._gemischt = "", text, True
        self._last_failed_cmd = None if pruefen and rc in (0, None) else cmd
        self.output.clear()
        self._append(f"$ {cmd}\n", self.fmt_hdr)
        if pruefen:
            self._append(_("— Ausgabe aus dem Terminal übernommen —\n"), self.fmt_hdr)
            self._append(text.rstrip() + "\n\n", self.fmt_out)
        else:
            self._append(_("— Fehlerausgabe aus dem Terminal übernommen —\n"), self.fmt_hdr)
            self._append(text.rstrip() + "\n\n", self.fmt_err)
        if not self._gemischt and self._wartet_auf_antwort():
            self._append(_("⚠ Das Programm hat eine Rückfrage gestellt, die ohne Terminal-Modus nicht beantwortet werden "
                           "kann. Es wurde nichts ausgeführt.\n\n"), self.fmt_err)
            self.statusBar().showMessage(_("Rückfrage ohne Antwortmöglichkeit – Befehl nicht ausgeführt."))
            self._last_failed_cmd = None
            cmd, vid = self._cmd, self._vorschlag_id
            if QMessageBox.question(
                    self, _("Rückfrage nicht beantwortbar"),
                    _("Der Befehl stellt eine Rückfrage (z. B. [Y/n]), der Terminal-Modus ist aber ausgeschaltet.\n\n"
                      "Jetzt im Terminal-Modus neu starten?")) == QMessageBox.StandardButton.Yes:
                QTimer.singleShot(0, lambda: self.start_command(cmd, False, vid, force_pty=True))
            return

        if rc == 0:
            self._append(_("✓ Erfolgreich (Exit-Code 0)\n\n"), self.fmt_ok)
        elif rc is not None:
            self._append(_("✗ Fehlgeschlagen (Exit-Code {rc})\n\n", rc=rc), self.fmt_err)
        self._befehl_id = self.db.befehl_speichern(cmd, self._cwd, rc, text, "terminal",
                                                   bool(self.cfg["ausgabe_speichern"]))
        self.statusBar().showMessage(
            _("Ausgabe aus dem Terminal übernommen – KI prüft …") if pruefen
            else _("Fehler aus dem Terminal übernommen – KI analysiert …"))
        self.start_analysis(cmd, rc, "", text, cwd=self._cwd, attempts=[], gemischt=True,
                            befehl_id=self._befehl_id, pruefen=pruefen, frage=frage)

    # ---------- Systemtray

    def _tray_einrichten(self):
        gewuenscht = bool(self.cfg.get("tray")) and QSystemTrayIcon.isSystemTrayAvailable()
        if not gewuenscht:
            if self.tray is not None:
                self.tray.hide()
                self.tray.deleteLater()
                self.tray = None
            QApplication.setQuitOnLastWindowClosed(True)
            return
        if self.tray is None:
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            self.tray.setToolTip(_("kifix – KI-Shell-Assistent"))
            menue = QMenu(self)
            menue.addAction(_("kifix öffnen"), self._nach_vorne)
            menue.addAction(_("KI-Chat öffnen"), lambda: self.ipc_empfangen({"aktion": "chat"}))
            menue.addSeparator()
            menue.addAction(_("Beenden"), self._beenden)
            self.tray.setContextMenu(menue)
            self._tray_menue = menue
            self.tray.activated.connect(self._tray_aktiviert)
        self.tray.show()
        QApplication.setQuitOnLastWindowClosed(False)

    def _tray_aktiviert(self, grund):
        if grund == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self._nach_vorne()

    def _beenden(self):
        self._wirklich_beenden = True
        self.close()
        QApplication.quit()

    # ---------- Einstellungen / Hilfe / Beenden

    def open_hilfe(self, abschnitt=None):
        """Zeigt die Hilfe (nicht modal); ``abschnitt`` ist ein Anker wie »ki-installation«."""
        if self._hilfe is None:
            self._hilfe = HilfeDialog(self)
        if abschnitt:
            self._hilfe.springe_zu(abschnitt)
        self._hilfe.show()
        self._hilfe.raise_()
        self._hilfe.activateWindow()

    def open_settings(self):
        dlg = SettingsDialog(self.cfg, self.askpass, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            dlg.apply_to(self.cfg)
            if dlg.klartext_hinweis:
                QMessageBox.information(
                    self, _("API-Key"),
                    _("Ein Passwortspeicher ist nicht verfügbar, der Key liegt deshalb im Klartext in "
                      "~/.config/kifix/config.json (nur für dich lesbar).\n\nSicherer: "
                      "sudo pacman -S python-keyring und kifix neu starten, dann Key nochmals speichern."))
            try:
                save_config(self.cfg)
                self._chat_ziel_aktualisieren()
                if self.tabs.currentIndex() == 3:
                    self._chat_vorwaermen()   # neues Modell bzw. neue keep_alive-Dauer gleich laden
                self._tray_einrichten()
                self.statusBar().showMessage(_("Einstellungen gespeichert."))
            except OSError as e:
                QMessageBox.warning(self, _("Speichern fehlgeschlagen"), str(e))

    # ---------- Verlauf (Datenbank)

    def refresh_history(self, *__):
        if self.db.con is None:
            self.hist_info.setText(_("Datenbank nicht verfügbar: {fehler}", fehler=self.db.fehler))
            return
        zeilen = self.db.verlauf(self.hist_suche.text().strip())
        self._hist_rows = {r["id"]: r for r in zeilen}
        t = self.hist_tabelle
        t.setRowCount(0)
        t.setRowCount(len(zeilen))
        for i, r in enumerate(zeilen):
            exit_text = "–" if r["exit_code"] is None else str(r["exit_code"])
            for j, wert in enumerate((r["zeit"], r["befehl"], exit_text, r["fix"] or "")):
                item = QTableWidgetItem(wert)
                if j == 0:
                    item.setData(Qt.ItemDataRole.UserRole, r["id"])
                if r["exit_code"] not in (0, None):
                    item.setForeground(self.fmt_err.foreground())
                t.setItem(i, j, item)
        self.hist_detail.clear()
        self.hist_info.setText(_("{n} Einträge · {datei}", n=self.db.anzahl(), datei=DB_FILE))

    def _hist_id(self):
        items = self.hist_tabelle.selectedItems()
        if not items:
            return None
        return self.hist_tabelle.item(items[0].row(), 0).data(Qt.ItemDataRole.UserRole)

    def on_hist_selected(self):
        r = self._hist_rows.get(self._hist_id())
        if r is None:
            self.hist_detail.clear()
            return
        exit_text = _("unbekannt") if r["exit_code"] is None else str(r["exit_code"])
        zeilen = [_("Befehl:") + f"      {r['befehl']}", _("Ordner:") + f"      {r['verzeichnis']}",
                  _("Exit-Code:") + f"   {exit_text}   ({r['modus']})"]
        if r["erklaerung"]:
            zeilen.append(_("Erklärung:") + f"   {r['erklaerung']}")
        if r["fix"]:
            zeilen.append(_("Behoben durch:") + f" {r['fix']}")
        if r["ausgabe"]:
            zeilen += ["", _("Fehlerausgabe (Auszug):"), r["ausgabe"]]
        self.hist_detail.setPlainText("\n".join(zeilen))

    def hist_use(self):
        r = self._hist_rows.get(self._hist_id())
        if r is not None:
            self.tabs.setCurrentIndex(0)
            self.cmd_edit.setText(r["befehl"])
            self.cmd_edit.setFocus()

    def hist_delete(self):
        eintrag_id = self._hist_id()
        if eintrag_id is None:
            return
        self.db.eintrag_loeschen(eintrag_id)
        self.completer.model().setStringList(self.db.befehle_fuer_vervollstaendigung())
        self.refresh_history()

    def hist_clear_all(self):
        antwort = QMessageBox.question(
            self, _("Verlauf löschen"),
            _("Wirklich alle gespeicherten Befehle, Analysen und Vorschläge löschen?\n"
              "Die KI verliert damit ihre bisherigen Erfahrungen."),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if antwort == QMessageBox.StandardButton.Yes:
            self.db.alles_loeschen()
            self.completer.model().setStringList([])
            self.refresh_history()

    def closeEvent(self, event):
        sitzung_endet = QGuiApplication.instance() is not None and QGuiApplication.instance().isSavingSession()
        if self.tray is not None and not self._wirklich_beenden and not sitzung_endet:
            event.ignore()   # im Tray weiterlaufen
            self.hide()
            if not self._tray_hinweis_gezeigt:
                self._tray_hinweis_gezeigt = True
                self.tray.showMessage(_("kifix läuft weiter"), _("Klick auf das Symbol öffnet das Fenster. "
                                      "Beenden: Rechtsklick → Beenden."), QSystemTrayIcon.MessageIcon.Information, 5000)
            return
        if self._pty is not None:
            self._cancelled = True
            self._kill_pid(self._pty["proc"].pid, signal.SIGKILL, gruppe=True)
            self._pty_cleanup()
        if self.proc is not None:
            self._cancelled = True
            self._kill(self.proc, signal.SIGKILL)
            self.proc.waitForFinished(1000)
        if self._thread is not None and self._thread.isRunning():
            self._thread.terminate()
            self._thread.wait(500)
        for th in (self._update_thread, self._update_check_thread, self._chat_thread, self._warm_thread):
            if th is not None and th.isRunning():
                th.requestInterruption()
                if not th.wait(2000):
                    th.terminate()
                    th.wait(500)
        self.db.schliessen()
        event.accept()

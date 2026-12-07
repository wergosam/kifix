"""Einstellungsdialog."""

import json
import urllib.parse

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..backends import (
    anthropic_key_name,
    geheimnis_lesen,
    geheimnis_loeschen,
    geheimnis_speichern,
    openai_key_name,
    openai_modelle,
    passwortspeicher_verfuegbar,
)
from ..i18n import SPRACHEN, _, anwenden
from ..ollama import hardware_info, modell_vorschlaege, mb, ollama_modellname, ollama_modelle
from ..konfig import DEFAULTS, KEEP_ALIVE_AUSWAHL, ONLINE_ANBIETER
from .design import gedaempft
from .setupdialog import SetupDialog


EIGNUNG_TEXT = {
    "gpu": "läuft auf der Grafikkarte (schnell)",
    "cpu": "läuft im Arbeitsspeicher (langsamer)",
    "zu_gross": "zu groß für diesen Rechner",
    "kein_platz": "zu wenig freier Speicherplatz zum Laden",
    "unbekannt": "Eignung unbekannt",
}


class OllamaModellDialog(QDialog):
    """Zeigt, welche Ollama-Modelle auf diesem Rechner laufen würden, und lässt eines davon wählen."""

    def __init__(self, url, aktuell, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Ollama-Modell wählen"))
        self.setMinimumSize(560, 420)
        self.gewaehlt = None
        lokal = (urllib.parse.urlparse(url).hostname or "localhost") in ("localhost", "127.0.0.1", "::1")
        self.hw = hardware_info() if lokal else {}
        installiert = ollama_modelle(url, timeout=2) or []

        lay = QVBoxLayout(self)
        if lokal:
            teile = []
            if self.hw.get("ram"):
                teile.append(_("Arbeitsspeicher: {gb} GB", gb=f"{self.hw['ram']:.1f}"))
            teile.append(_("Grafikspeicher: {gb} GB", gb=f"{self.hw['vram']:.1f}") if self.hw.get("vram")
                         else _("keine geeignete Grafikkarte erkannt"))
            if self.hw.get("platz") is not None:
                teile.append(_("frei auf der Festplatte: {gb} GB", gb=f"{self.hw['platz']:.0f}"))
            kopf = " · ".join(teile)
        else:
            kopf = _("Ollama läuft auf einem anderen Rechner – dessen Hardware kann nicht geprüft werden.")
        lbl = QLabel(kopf)
        lbl.setWordWrap(True)
        lay.addWidget(lbl)

        self.liste = QListWidget()
        for name, gb, text, eignung, ist in modell_vorschlaege(self.hw, installiert):
            zeile = name + ("  (" + mb(gb * (1 << 30)) + ")" if gb else "")
            zeile += "  –  " + (_("installiert") if ist else _("nicht installiert"))
            zeile += "\n    " + _(EIGNUNG_TEXT[eignung]) + (" · " + _(text) if text else "")
            item = QListWidgetItem(zeile)
            item.setData(Qt.ItemDataRole.UserRole, name)
            if eignung in ("zu_gross", "kein_platz"):
                item.setForeground(self.palette().placeholderText())
            self.liste.addItem(item)
            if ollama_modellname(name) == ollama_modellname(aktuell):
                self.liste.setCurrentItem(item)
        if self.liste.currentRow() < 0 and self.liste.count():
            self.liste.setCurrentRow(0)
        self.liste.itemDoubleClicked.connect(lambda __: self.accept())
        lay.addWidget(self.liste, 1)

        hinweis = QLabel(_("Noch nicht installierte Modelle werden beim nächsten Start (oder über »Lokale KI jetzt "
                           "prüfen / installieren …«) heruntergeladen. Die Größen sind Richtwerte."))
        hinweis.setWordWrap(True)
        gedaempft(hinweis)
        lay.addWidget(hinweis)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText(_("Übernehmen"))
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText(_("Abbrechen"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def accept(self):
        item = self.liste.currentItem()
        self.gewaehlt = item.data(Qt.ItemDataRole.UserRole) if item else None
        super().accept()


class SettingsDialog(QDialog):
    def __init__(self, cfg, askpass, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.setWindowTitle("Einstellungen")
        self.setMinimumWidth(520)
        form = QFormLayout()

        # Sprache: wirkt sofort (Vorschau); »Abbrechen« stellt die bisherige Sprache wieder her
        self._sprache_alt = cfg.get("sprache", "auto")
        self.sprache = QComboBox()
        self.sprache.addItem("Automatisch (Systemsprache)", "auto")
        for code, name in SPRACHEN.items():
            self.sprache.addItem(name, code)
        self.sprache.setCurrentIndex(max(0, self.sprache.findData(self._sprache_alt)))
        form.addRow("Sprache:", self.sprache)

        # Dunkler Modus: wirkt sofort (Vorschau); »Abbrechen« stellt das bisherige Aussehen wieder her
        self._dunkel_alt = bool(cfg.get("dunkelmodus", False))
        self.dunkel_chk = QCheckBox("Dunkler Modus (dunkle statt helle Blautöne)")
        self.dunkel_chk.setChecked(self._dunkel_alt)
        self.dunkel_chk.setToolTip("Schaltet die ganze Oberfläche auf dunkle Blautöne um. Der Modus lässt sich nur\n"
                                   "hier in den Einstellungen ändern; »Abbrechen« stellt das bisherige Aussehen wieder her.")
        form.addRow(self.dunkel_chk)

        self.backend = QComboBox()
        self.backend.addItem("Anthropic (Cloud)", "anthropic")
        self.backend.addItem("Ollama (lokal)", "ollama")
        self.backend.addItem("Online-KI, OpenAI-kompatibel (Groq, Mistral …)", "openai")
        self.backend.setCurrentIndex(max(0, self.backend.findData(cfg["backend"])))
        form.addRow("KI-Backend:", self.backend)

        self.a_model = QLineEdit(cfg["anthropic"]["model"])
        self.a_env = QLineEdit(cfg["anthropic"]["api_key_env"])
        self.a_key = QLineEdit(cfg["anthropic"].get("api_key", ""))
        self.a_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.a_key.setPlaceholderText("leer = Umgebungsvariable verwenden")
        self.a_key.setToolTip("Wird im Klartext in ~/.config/kifix/config.json gespeichert (Rechte 600).")
        form.addRow("Anthropic-Modell:", self.a_model)
        form.addRow("Variable für API-Key:", self.a_env)
        form.addRow("API-Key (optional):", self.a_key)

        self.p_preset = QComboBox()
        for name in ONLINE_ANBIETER:
            self.p_preset.addItem(name, name)
        self.p_preset.addItem("Eigener Anbieter", "")
        self.p_url = QLineEdit(cfg["openai"]["url"])
        self.p_model = QLineEdit(cfg["openai"]["model"])
        self.p_env = QLineEdit(cfg["openai"]["api_key_env"])
        self.p_key = QLineEdit(cfg["openai"].get("api_key", ""))
        self.p_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._ps_ok = passwortspeicher_verfuegbar()
        gespeichert = bool(geheimnis_lesen(openai_key_name(cfg))) if self._ps_ok else False
        self.p_key.setPlaceholderText(
            "im Passwortspeicher gespeichert – neuen Key hier eintragen zum Ersetzen" if gespeichert
            else "leer = Umgebungsvariable verwenden")
        self.p_key.setToolTip(
            "Wird im Passwortspeicher (KDE Wallet) abgelegt." if self._ps_ok else
            "Wird im Klartext in ~/.config/kifix/config.json gespeichert (Rechte 600).\n"
            "Für den Passwortspeicher: sudo pacman -S python-keyring")
        self.p_preset.setCurrentIndex(max(0, self.p_preset.findData(cfg["openai"].get("name", ""))))
        self.p_preset.currentIndexChanged.connect(self._preset_gewaehlt)
        form.addRow("Online-Anbieter:", self.p_preset)
        form.addRow("Online-URL:", self.p_url)
        modell_zeile = QHBoxLayout()
        modell_zeile.addWidget(self.p_model, 1)
        btn_modelle = QPushButton("Modelle abrufen …")
        btn_modelle.setToolTip("Fragt beim Dienst ab, welche Modelle aktuell verfügbar sind (benötigt den API-Key).")
        btn_modelle.clicked.connect(self._modelle_abrufen)
        modell_zeile.addWidget(btn_modelle)
        self.p_modell_knopf = btn_modelle
        form.addRow("Online-Modell:", modell_zeile)
        form.addRow("Key-Variable (Online):", self.p_env)
        form.addRow("API-Key (Online, optional):", self.p_key)
        if self._ps_ok:
            btn_ps = QPushButton("Gespeicherte API-Keys aus dem Passwortspeicher löschen")
            btn_ps.clicked.connect(self._keys_loeschen)
            form.addRow(btn_ps)
        else:
            hinweis_ps = QLabel("API-Keys liegen im Klartext in config.json (Rechte 600). Sicherer: "
                                "<code>sudo pacman -S python-keyring</code> und kifix neu starten.")
            hinweis_ps.setWordWrap(True)
            gedaempft(hinweis_ps)
            form.addRow(hinweis_ps)
        self.klartext_hinweis = False

        self.o_url = QLineEdit(cfg["ollama"]["url"])
        self.o_model = QLineEdit(cfg["ollama"]["model"])
        form.addRow("Ollama-URL:", self.o_url)
        o_zeile = QHBoxLayout()
        o_zeile.addWidget(self.o_model, 1)
        btn_o = QPushButton("Modelle prüfen …")
        btn_o.setToolTip("Zeigt, welche Ollama-Modelle auf diesem Rechner laufen würden (Arbeitsspeicher,\n"
                         "Grafikspeicher, freier Platz), und lässt eines davon auswählen.")
        btn_o.clicked.connect(self._ollama_modelle_pruefen)
        o_zeile.addWidget(btn_o)
        self.o_modell_knopf = btn_o
        form.addRow("Ollama-Modell:", o_zeile)
        self.o_keep = QComboBox()
        for text, wert in KEEP_ALIVE_AUSWAHL:
            self.o_keep.addItem(text, wert)
        akt = str(cfg["ollama"].get("keep_alive", "10m"))
        if self.o_keep.findData(akt) < 0:
            self.o_keep.addItem(akt, akt)
        self.o_keep.setCurrentIndex(self.o_keep.findData(akt))
        self.o_keep.setToolTip("So lange bleibt das Modell nach der letzten Anfrage im Arbeitsspeicher.\n"
                               "Länger = schnellere Folgeantworten, aber dauerhaft belegter RAM.")
        form.addRow("Modell im Speicher halten:", self.o_keep)

        self.max_z = QSpinBox()
        self.max_z.setRange(500, 20000)
        self.max_z.setSingleStep(500)
        self.max_z.setValue(int(cfg["max_zeichen"]))
        self.max_z.setSuffix(" Zeichen")
        self.timeout = QSpinBox()
        self.timeout.setRange(10, 300)
        self.timeout.setValue(int(cfg["timeout"]))
        self.timeout.setSuffix(" s")
        form.addRow("Max. Fehlertext an KI:", self.max_z)
        form.addRow("Zeitlimit KI-Anfrage:", self.timeout)

        self.auto = QCheckBox("Bei Fehler automatisch analysieren")
        self.auto.setChecked(bool(cfg["auto_analyse"]))
        self.sudo = QCheckBox("sudo mit grafischer Passwortabfrage (sudo -A, nur ohne Terminal-Modus)")
        self.sudo.setChecked(bool(cfg["sudo_askpass"]) and askpass is not None)
        if askpass is None:
            self.sudo.setEnabled(False)
            self.sudo.setToolTip("Kein Askpass-Programm gefunden (Paket ksshaskpass installieren).")
        self.pty = QCheckBox("Erweitert: Terminal-Modus (PTY) verwenden (empfohlen)")
        self.pty.setChecked(bool(cfg["pty_modus"]))
        self.pty.setToolTip("An (Standard): Farben, Rückfragen wie [Y/n] und Passwortabfragen funktionieren.\n"
                            "Aus: stderr wird rot und getrennt an die KI übergeben, aber Programme mit\n"
                            "Rückfragen (pacman, apt, …) können nicht antworten und brechen ab.")
        self.hist = QCheckBox("Befehls-Historie (Datenbank) der KI als Kontext mitgeben")
        self.hist.setChecked(bool(cfg["historie_nutzen"]))
        self.hist.setToolTip("Die letzten Befehle und Erfahrungen aus ähnlichen früheren Fehlern\n"
                             "werden (bereinigt) an das KI-Backend gesendet.")
        self.man_chk = QCheckBox("Optionsübersicht aus der man-Seite als Kontext mitgeben")
        self.man_chk.setChecked(bool(cfg.get("man_kontext", True)))
        self.man_chk.setToolTip("Zum betroffenen bzw. besprochenen Programm wird ein kurzer Auszug der Optionen\n"
                                "aus der man-Seite (und bei Arch das Paket mit Version) an die KI gesendet.\n"
                                "Das verringert erfundene Optionen, verlängert aber die Anfrage etwas.")
        self.tray_chk = QCheckBox("Symbol im Systemtray anzeigen (Fenster schließen = im Tray weiterlaufen)")
        self.tray_chk.setChecked(bool(cfg.get("tray", False)))
        self.tray_chk.setToolTip("Dann erreichst du kifix per Klick auf das Symbol. Beenden: Rechtsklick → Beenden\n"
                                 "oder Strg+Q.")
        self.chatsp_chk = QCheckBox("KI-Chats speichern (Chat-Verlauf)")
        self.chatsp_chk.setChecked(bool(cfg.get("chat_speichern", True)))
        self.chatsp_chk.setToolTip("Chats bleiben in der lokalen Datenbank (~/.local/share/kifix) und lassen sich im\n"
                                   "Chat-Tab unter »Verlauf …« wieder öffnen, exportieren und löschen.")
        self.aus = QCheckBox("Fehlerausgabe in der Datenbank speichern")
        self.aus.setChecked(bool(cfg["ausgabe_speichern"]))
        self.aus.setToolTip("Gespeichert wird nur ein bereinigter Auszug bei fehlgeschlagenen Befehlen.\n"
                            "Ohne diese Option kann die KI ähnliche Fehler nicht wiedererkennen.")
        form.addRow(self.auto)
        form.addRow(self.pty)
        form.addRow(self.sudo)
        form.addRow(self.hist)
        form.addRow(self.man_chk)
        form.addRow(self.tray_chk)
        form.addRow(self.chatsp_chk)
        form.addRow(self.aus)
        self.setup_chk = QCheckBox("Lokale KI beim Start prüfen und fehlende Teile automatisch installieren")
        self.setup_chk.setChecked(bool(cfg.get("auto_setup", True)))
        self.update_chk = QCheckBox("Beim Start prüfen, ob eine neue Ollama-Version verfügbar ist (nur Rückfrage)")
        self.update_chk.setChecked(bool(cfg.get("ollama_update_check", False)))
        self.update_chk.setToolTip("Es wird nur nachgefragt, ob eine neue Version erschienen ist.\n"
                                   "Heruntergeladen wird erst nach deiner Bestätigung – nie automatisch.")
        btn_setup = QPushButton("Lokale KI jetzt prüfen / installieren …")
        btn_setup.clicked.connect(self._setup_jetzt)
        btn_upd = QPushButton("Ollama-Update prüfen …")
        btn_upd.clicked.connect(self._update_jetzt)
        form.addRow(self.setup_chk)
        form.addRow(self.update_chk)
        form.addRow(btn_setup)
        form.addRow(btn_upd)

        hinweis = QLabel("Vor dem Senden werden Passwörter, Tokens und URL-Zugangsdaten entfernt – "
                         "das ist keine Garantie. Für sensible Umgebungen: Ollama (lokal).")
        hinweis.setWordWrap(True)
        gedaempft(hinweis)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.button(QDialogButtonBox.StandardButton.Ok).setText("Speichern")
        bb.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(hinweis)
        lay.addWidget(bb)

        self.backend.currentIndexChanged.connect(self._toggle)
        self._toggle()
        anwenden(self)
        self.sprache.currentIndexChanged.connect(self._sprache_gewaehlt)
        self.dunkel_chk.toggled.connect(self._dunkel_gewaehlt)

    def _dunkel_gewaehlt(self, an):
        """Schaltet Hauptfenster und diesen Dialog sofort auf hell bzw. dunkel um."""
        win = self.parent()
        if win is not None and hasattr(win, "design_umschalten"):
            win.design_umschalten(an)

    def _sprache_gewaehlt(self):
        """Schaltet Hauptfenster und diesen Dialog sofort auf die gewählte Sprache um."""
        win = self.parent()
        if win is not None and hasattr(win, "sprache_umschalten"):
            win.sprache_umschalten(self.sprache.currentData())
        anwenden(self)

    def reject(self):
        if self.dunkel_chk.isChecked() != self._dunkel_alt:
            win = self.parent()
            if win is not None and hasattr(win, "design_umschalten"):
                win.design_umschalten(self._dunkel_alt)
        if self.sprache.currentData() != self._sprache_alt:
            win = self.parent()
            if win is not None and hasattr(win, "sprache_umschalten"):
                win.sprache_umschalten(self._sprache_alt)
        super().reject()

    def _keys_loeschen(self):
        antwort = QMessageBox.question(
            self, _("Keys löschen"), _("Die im Passwortspeicher abgelegten API-Keys (Anthropic und Online-Anbieter) "
                                       "wirklich löschen?"), QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if antwort == QMessageBox.StandardButton.Yes:
            geheimnis_loeschen(anthropic_key_name(self._cfg))
            for name in list(ONLINE_ANBIETER) + ["Online-KI", self._cfg["openai"].get("name", "")]:
                geheimnis_loeschen("openai-" + name)
            self.p_key.setPlaceholderText(_("leer = Umgebungsvariable verwenden"))

    def _setup_jetzt(self):
        cfg2 = json.loads(json.dumps(self._cfg))
        self.apply_to(cfg2, speichern=False)
        SetupDialog(cfg2, self).exec()

    def _update_jetzt(self):
        win = self.parent()
        if win is not None and hasattr(win, "ollama_update_pruefen_gui"):
            win.ollama_update_pruefen_gui(manuell=True)

    def _modelle_abrufen(self):
        cfg2 = json.loads(json.dumps(self._cfg))
        self.apply_to(cfg2, speichern=False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            modelle = openai_modelle(cfg2)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, _("Modelle abrufen"), str(e))
            return
        QApplication.restoreOverrideCursor()
        if not modelle:
            QMessageBox.information(self, _("Modelle abrufen"), _("Der Dienst hat keine Modelle gemeldet."))
            return
        aktuell = self.p_model.text().strip()
        wahl, ok = QInputDialog.getItem(self, _("Modell wählen"), _("{n} Modelle verfügbar:", n=len(modelle)), modelle,
                                        modelle.index(aktuell) if aktuell in modelle else 0, False)
        if ok and wahl:
            self.p_model.setText(wahl)

    def _ollama_modelle_pruefen(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            dlg = OllamaModellDialog(self.o_url.text().strip() or DEFAULTS["ollama"]["url"],
                                     self.o_model.text().strip(), self)
        finally:
            QApplication.restoreOverrideCursor()
        if dlg.exec() and dlg.gewaehlt:
            self.o_model.setText(dlg.gewaehlt)

    def _preset_gewaehlt(self):
        vorlage = ONLINE_ANBIETER.get(self.p_preset.currentData())
        if vorlage:
            self.p_url.setText(vorlage["url"])
            self.p_model.setText(vorlage["model"])
            self.p_env.setText(vorlage["api_key_env"])

    def _toggle(self):
        b = self.backend.currentData()
        for w in (self.a_model, self.a_env, self.a_key):
            w.setEnabled(b == "anthropic")
        for w in (self.p_preset, self.p_url, self.p_model, self.p_env, self.p_key, self.p_modell_knopf):
            w.setEnabled(b == "openai")
        for w in (self.o_url, self.o_model, self.o_modell_knopf, self.o_keep):
            w.setEnabled(b == "ollama")

    def _key_uebernehmen(self, abschnitt, name, text, speichern):
        """Eingetragenen Key bevorzugt im Passwortspeicher ablegen; sonst (oder bei Fehler) in config.json."""
        if not text:
            abschnitt["api_key"] = ""   # Klartext-Key entfernt; ein Eintrag im Passwortspeicher bleibt
        elif speichern and geheimnis_speichern(name, text):
            abschnitt["api_key"] = ""
        else:
            abschnitt["api_key"] = text
            if speichern:
                self.klartext_hinweis = True

    def apply_to(self, cfg, speichern=True):
        cfg["backend"] = self.backend.currentData()
        cfg["sprache"] = self.sprache.currentData() or "auto"
        cfg["dunkelmodus"] = self.dunkel_chk.isChecked()
        cfg["anthropic"]["model"] = self.a_model.text().strip() or DEFAULTS["anthropic"]["model"]
        cfg["anthropic"]["api_key_env"] = self.a_env.text().strip() or DEFAULTS["anthropic"]["api_key_env"]
        self._key_uebernehmen(cfg["anthropic"], anthropic_key_name(cfg), self.a_key.text().strip(), speichern)
        cfg["openai"]["name"] = self.p_preset.currentData() or "Online-KI"
        cfg["openai"]["url"] = self.p_url.text().strip() or DEFAULTS["openai"]["url"]
        cfg["openai"]["model"] = self.p_model.text().strip() or DEFAULTS["openai"]["model"]
        cfg["openai"]["api_key_env"] = self.p_env.text().strip() or DEFAULTS["openai"]["api_key_env"]
        self._key_uebernehmen(cfg["openai"], openai_key_name(cfg), self.p_key.text().strip(), speichern)
        cfg["ollama"]["url"] = self.o_url.text().strip() or DEFAULTS["ollama"]["url"]
        cfg["ollama"]["model"] = self.o_model.text().strip() or DEFAULTS["ollama"]["model"]
        cfg["ollama"]["keep_alive"] = self.o_keep.currentData() or DEFAULTS["ollama"]["keep_alive"]
        cfg["max_zeichen"] = self.max_z.value()
        cfg["timeout"] = self.timeout.value()
        cfg["auto_analyse"] = self.auto.isChecked()
        cfg["auto_setup"] = self.setup_chk.isChecked()
        cfg["ollama_update_check"] = self.update_chk.isChecked()
        cfg["pty_modus"] = self.pty.isChecked()
        cfg["historie_nutzen"] = self.hist.isChecked()
        cfg["man_kontext"] = self.man_chk.isChecked()
        cfg["tray"] = self.tray_chk.isChecked()
        cfg["chat_speichern"] = self.chatsp_chk.isChecked()
        cfg["ausgabe_speichern"] = self.aus.isChecked()
        if self.sudo.isEnabled():
            cfg["sudo_askpass"] = self.sudo.isChecked()

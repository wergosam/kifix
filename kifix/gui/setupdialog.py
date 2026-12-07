"""Dialog für die Einrichtung der lokalen KI."""

import re
import shutil
from html import escape

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QDialog, QLabel, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

from ..i18n import _, anwenden
from ..ollama import OLLAMA_INSTALL_CMD, _ist_kifix_ollama, ollama_binary
from ..threads import SetupThread, SystemUpdateThread


class SetupDialog(QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lokale KI einrichten")
        self.setMinimumWidth(580)
        self.ok = False
        self.status = QLabel("Prüfe lokale KI …")
        self.status.setWordWrap(True)
        self.balken = QProgressBar()
        self.balken.setRange(0, 0)
        self.protokoll = QPlainTextEdit()
        self.protokoll.setReadOnly(True)
        self.protokoll.setMaximumBlockCount(500)
        self.protokoll.setMinimumHeight(140)
        self.protokoll.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.cfg = cfg
        self.btn = QPushButton("Abbrechen")
        self.btn.clicked.connect(self.reject)
        self.btn_update = QPushButton("Ollama jetzt aktualisieren (Administratorrechte) …")
        self.btn_update.clicked.connect(self._system_update)
        self.btn_update.hide()
        self.sys_th = None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("<b>Die lokale KI wird eingerichtet</b> – danach funktioniert kifix auch offline.<br>"
                             "Nur beim ersten Mal nötig; der Modell-Download ist einmalig."))
        lay.addWidget(self.status)
        lay.addWidget(self.balken)
        lay.addWidget(self.protokoll)
        lay.addWidget(self.btn_update, 0, Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignRight)
        anwenden(self)
        self._setup_starten()

    def _setup_starten(self):
        self.th = SetupThread(self.cfg, self)
        self.th.log.connect(self.protokoll.appendPlainText)
        self.th.fortschritt.connect(self._fortschritt)
        self.th.fertig.connect(self._fertig)
        self.th.start()

    def _system_update(self):
        if not shutil.which("pkexec"):
            self.protokoll.appendPlainText(_("pkexec fehlt. Bitte im Terminal ausführen:\n  {befehl}", befehl=OLLAMA_INSTALL_CMD))
            return
        if not shutil.which("curl"):
            self.protokoll.appendPlainText(_("»curl« fehlt – bitte installieren (Arch: sudo pacman -S curl)."))
            return
        antwort = QMessageBox.question(
            self, _("Ollama aktualisieren"),
            _("Das offizielle Ollama-Installationsskript wird mit Administratorrechten ausgeführt:\n\n"
              "{befehl}\n\nFortfahren?", befehl=OLLAMA_INSTALL_CMD),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if antwort != QMessageBox.StandardButton.Yes:
            return
        self.btn_update.setEnabled(False)
        self.btn.setText(_("Abbrechen"))
        self.btn.clicked.disconnect()
        self.btn.clicked.connect(self.reject)
        self.status.setText(_("Ollama wird aktualisiert …"))
        self.balken.setRange(0, 0)
        self.sys_th = SystemUpdateThread(self)
        self.sys_th.log.connect(self.protokoll.appendPlainText)
        self.sys_th.fertig.connect(self._system_update_fertig)
        self.sys_th.start()

    def _system_update_fertig(self, ok, text):
        self.protokoll.appendPlainText(text)
        if ok:
            self.btn_update.hide()
            self.status.setText(_("Ollama aktualisiert – Einrichtung wird fortgesetzt …"))
            self._setup_starten()  # Modell laden usw. mit der neuen Version
        else:
            self.btn_update.setEnabled(True)
            self.balken.setRange(0, 100)
            self.balken.setValue(0)
            self.status.setText(f"<span style='color:#c0392b'>{_('Update fehlgeschlagen:')}</span> {escape(text)}")
            self.btn.setText(_("Schließen"))
            self.btn.clicked.disconnect()
            self.btn.clicked.connect(self.accept)

    def _fortschritt(self, prozent, text):
        self.status.setText(text)
        if prozent < 0:
            self.balken.setRange(0, 0)
        else:
            self.balken.setRange(0, 100)
            self.balken.setValue(prozent)

    def _fertig(self, ok, text):
        self.ok = ok
        self.balken.setRange(0, 100)
        self.balken.setValue(100 if ok else 0)
        self.btn.setText(_("Schließen"))
        self.btn.clicked.disconnect()
        self.btn.clicked.connect(self.accept)
        if ok:
            self.status.setText(escape(text))
            QTimer.singleShot(1200, self.accept)
        else:
            self.status.setText(f"<span style='color:#c0392b'>{_('Einrichtung fehlgeschlagen:')}</span> {escape(text)}")
            self.protokoll.appendPlainText(text)
            binary = ollama_binary()
            if binary and not _ist_kifix_ollama(binary) and re.search(r"(?i)newer version|neuere", text):
                self.btn_update.show()  # systemweite, veraltete Installation: Update mit Root anbieten

    def reject(self):
        if self.sys_th is not None and self.sys_th.isRunning():
            self.sys_th.requestInterruption()
            self.sys_th.wait(1500)
        if self.th.isRunning():
            self.th.requestInterruption()
            if not self.th.wait(1500):
                self.th.terminate()
                self.th.wait(500)
        super().reject()

"""Rauchtest der Oberfläche (ohne Bildschirm): Fenster und Dialoge müssen sich fehlerfrei aufbauen lassen.

Läuft in einem eigenen Prozess, damit ein Qt-Absturz nur diesen Test trifft. Der Einrichtungsdialog
(SetupDialog) wird bewusst nicht erzeugt: er startet sofort den Download der lokalen KI.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PyQt6.QtWidgets")

WURZEL = Path(__file__).resolve().parent.parent

SKRIPT = r"""
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from kifix.gui.hauptfenster import MainWindow
from kifix.gui.einstellungen import SettingsDialog
from kifix.gui.widgets import ChatVerlaufDialog
w = MainWindow()
w.show()
SettingsDialog(w.cfg, w.askpass, w)
ChatVerlaufDialog(w.db, w)
from kifix.gui.einstellungen import OllamaModellDialog
md = OllamaModellDialog(w.cfg['ollama']['url'], w.cfg['ollama']['model'], w)
assert md.liste.count() >= 10 and md.liste.currentItem() is not None
assert not w.analyse_split.isHidden()          # KI-Analyse/-Details sind in den normalen Tabs sichtbar ...
w.tabs.setCurrentIndex(3)
assert w.analyse_split.isHidden()              # ... im KI-Chat aber ausgeblendet
w.tabs.setCurrentIndex(0)
assert not w.analyse_split.isHidden()
w.tabs.setCurrentIndex(2)
assert w.analyse_split.isHidden()              # auch im Verlauf ausgeblendet
w.tabs.setCurrentIndex(1)
assert not w.analyse_split.isHidden()          # »Fehlertext einfügen« braucht die Analyse weiterhin
w.tabs.setCurrentIndex(3)
lay = w.tabs.widget(3).layout()
assert lay.itemAt(0).layout().indexOf(w.chat_edit) >= 0                 # Eingabezeile ganz oben
assert not hasattr(w, "chat_backend") and not hasattr(w, "chat_modell")  # keine Sonderauswahl für den Chat
assert lay.itemAt(lay.count() - 1).widget().widget(0) is w.chat_view   # Antwortverlauf darunter, zuletzt
w.aktiv.start("analyse", "KI analysiert")                # Anzeige läuft, Text mit Spinner und Laufzeit
assert w.aktiv.laeuft("analyse") and not w.aktiv.isHidden() and "KI analysiert" in w.aktiv.text()
w.aktiv.ende("analyse", "Analyse beendet")
assert not w.aktiv.laeuft("analyse") and w.aktiv.text().startswith("✓ Analyse beendet")
assert w.cfg["dunkelmodus"] is False and w.palette().window().color().lightness() > 128   # Standard: hell (blau)
w.design_umschalten(True)                                    # Dunkelmodus (wird nur in den Einstellungen geschaltet)
assert w.cfg["dunkelmodus"] is True and w.palette().window().color().lightness() < 128 and w._dunkel
w.design_umschalten(False)
assert w.cfg["dunkelmodus"] is False and w.palette().window().color().lightness() > 128 and not w._dunkel
dlg = SettingsDialog(w.cfg, w.askpass, w)
dlg.dunkel_chk.setChecked(True)                              # Vorschau sofort
assert w.palette().window().color().lightness() < 128
dlg.reject()                                                 # Abbrechen stellt das helle Design wieder her
assert w.palette().window().color().lightness() > 128 and w.cfg["dunkelmodus"] is False
w.close()
print("GUI-OK")
"""


def test_fenster_und_dialoge_bauen_sich_auf(tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path / "c"),
               XDG_DATA_HOME=str(tmp_path / "d"), XDG_RUNTIME_DIR=str(tmp_path), PYTHONPATH=str(WURZEL))
    erg = subprocess.run([sys.executable, "-c", SKRIPT], capture_output=True, text=True, env=env, timeout=60,
                         cwd=tmp_path)
    assert erg.returncode == 0 and "GUI-OK" in erg.stdout, erg.stderr

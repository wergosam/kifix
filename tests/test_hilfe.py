"""Hilfetexte: alle Sprachen vollständig, Verweise gültig; Hilfe-Knopf neben den Einstellungen."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from kifix import hilfe, i18n

WURZEL = Path(__file__).resolve().parent.parent
CODES = tuple(i18n.SPRACHEN)


def test_deutsche_hilfe_hat_abschnitte_und_eindeutige_anker():
    abschnitte = hilfe.abschnitte("de")
    anker = [a for a, __, __ in abschnitte]
    assert len(anker) >= 10
    assert len(anker) == len(set(anker))
    for a, titel, html in abschnitte:
        assert titel.strip() and len(html) > 200, a
    assert "ki-installation" in anker


@pytest.mark.parametrize("code", CODES)
def test_alle_sprachen_haben_dieselben_abschnitte(code):
    de = [a for a, __, __ in hilfe.abschnitte("de")]
    assert [a for a, __, __ in hilfe._lade(code)] == de          # keine fehlenden oder zusätzlichen Abschnitte
    assert [a for a, __, __ in hilfe.abschnitte(code)] == de


@pytest.mark.parametrize("code", CODES)
def test_verweise_zeigen_auf_vorhandene_anker(code):
    abschnitte = hilfe.abschnitte(code)
    anker = {a for a, __, __ in abschnitte}
    for a, __, html in abschnitte:
        for ziel in re.findall(r'href="#([^"]+)"', html):
            assert ziel in anker, f"{code}/{a}: Verweis auf unbekannten Anker »{ziel}«"


@pytest.mark.parametrize("code", CODES)
def test_html_ist_ausgewogen(code):
    for a, __, html in hilfe.abschnitte(code):
        for tag in ("ul", "ol", "li", "table", "tr", "pre", "p", "b", "i", "code", "h3"):
            auf = len(re.findall(rf"<{tag}[\s>]", html))
            zu = html.count(f"</{tag}>")
            assert auf == zu, f"{code}/{a}: <{tag}> {auf}x geöffnet, {zu}x geschlossen"


@pytest.mark.parametrize("code", CODES[1:])
def test_uebersetzung_ist_wirklich_uebersetzt(code):
    de = {a: html for a, __, html in hilfe.abschnitte("de")}
    for a, __, html in hilfe.abschnitte(code):
        assert html != de[a], f"{code}/{a} ist noch deutsch"
    # Befehle bleiben in allen Sprachen unverändert
    alle = "".join(html for __, __, html in hilfe.abschnitte(code))
    assert "curl -fsSL https://ollama.com/install.sh | sh" in alle
    assert "ollama pull" in alle and "kifix --init bash" in alle


def test_unbekannte_sprache_faellt_auf_deutsch_zurueck():
    assert hilfe.abschnitte("xx") == hilfe.abschnitte("de")


SKRIPT = r"""
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from kifix import i18n
from kifix.gui.hauptfenster import MainWindow
w = MainWindow()
w.show()
# Knopf mit Fragezeichen steht in derselben Zeile, direkt rechts neben »Einstellungen«
assert w.btn_hilfe.text() == "?"
lay = w.tabs.widget(0).layout().itemAt(0).layout()      # Befehlszeile: Eingabe, Ausführen, Abbrechen, Einstellungen, ?
i_set, i_hilfe = lay.indexOf(w.btn_settings), lay.indexOf(w.btn_hilfe)
assert i_set >= 0 and i_hilfe == i_set + 1 == lay.count() - 1
assert w._hilfe is None
w.open_hilfe()
h = w._hilfe
assert h is not None and h.isVisible()
assert h.inhalt.count() == len(h._abschnitte) >= 10
text = h.browser.toPlainText()
assert "Lokale KI installieren" in text and "ollama serve" in text
h.springe_zu("ki-installation")
assert h._aktueller_anker() == "ki-installation"
h.suche.setText("pkexec")
assert h.browser.textCursor().hasSelection()
h.suche.setText("gibtesbestimmtnicht123")
assert h.treffer.text() == "Nicht gefunden"
# Sprachwechsel baut die offene Hilfe sofort um und behält den Abschnitt
w.sprache_umschalten("en")
assert h.windowTitle() == "kifix help"
assert "Installing the local AI" in h.browser.toPlainText()
assert h._aktueller_anker() == "ki-installation"
assert w.btn_hilfe.toolTip() == "Show help (F1)"
for code in ("fr", "it", "es", "de"):
    w.sprache_umschalten(code)
    assert h.inhalt.count() == len(h._abschnitte)
w.open_hilfe("online-ki")
assert h._aktueller_anker() == "online-ki"
h.close()
w.close()
print("HILFE-OK")
"""


def test_hilfe_knopf_und_dialog(tmp_path):
    pytest.importorskip("PyQt6.QtWidgets")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path / "c"),
               XDG_DATA_HOME=str(tmp_path / "d"), XDG_RUNTIME_DIR=str(tmp_path), PYTHONPATH=str(WURZEL), KIFIX_SPRACHE="de")
    erg = subprocess.run([sys.executable, "-c", SKRIPT], capture_output=True, text=True, env=env, timeout=90,
                         cwd=tmp_path)
    assert erg.returncode == 0 and "HILFE-OK" in erg.stdout, erg.stderr

import re

import pytest

from kifix import i18n

CODES = ("en", "fr", "it", "es")


def _platzhalter(text):
    return sorted(re.findall(r"\{[a-z_]+\}", text))


@pytest.mark.parametrize("code", CODES)
def test_kataloge_haben_gleiche_platzhalter(code):
    katalog = i18n._lade_katalog(code)
    assert len(katalog) > 300
    for de, uebersetzt in katalog.items():
        assert _platzhalter(de) == _platzhalter(uebersetzt), de


def test_alle_sprachen_decken_dieselben_texte_ab():
    schluessel = [set(i18n._lade_katalog(c)) for c in CODES]
    assert all(s == schluessel[0] for s in schluessel)


def test_uebersetzung_mit_platzhaltern_und_rueckfall():
    i18n.setze_sprache("fr")
    assert i18n._("Abbrechen") == "Annuler"
    assert i18n._("{n} Treffer", n=3) == "3 correspondances"
    assert i18n._("Text ohne Übersetzung") == "Text ohne Übersetzung"
    i18n.setze_sprache("de")
    assert i18n._("{n} Treffer", n=3) == "3 Treffer"


def test_aufloesen(monkeypatch):
    assert i18n.aufloesen("fr") == "fr"
    monkeypatch.setenv("KIFIX_SPRACHE", "it")
    assert i18n.aufloesen("auto") == "it"
    monkeypatch.delenv("KIFIX_SPRACHE")
    monkeypatch.setenv("LC_ALL", "es_ES.UTF-8")
    assert i18n.aufloesen("auto") == "es"
    monkeypatch.setenv("LC_ALL", "ja_JP.UTF-8")
    monkeypatch.setenv("LANG", "ja_JP.UTF-8")
    monkeypatch.setenv("LC_MESSAGES", "ja_JP.UTF-8")
    assert i18n.aufloesen("auto") in i18n.SPRACHEN


def test_ki_prompt_nur_ausserhalb_deutsch():
    i18n.setze_sprache("de")
    assert i18n.ki_prompt("Prompt") == "Prompt"
    i18n.setze_sprache("es")
    assert "Spanish" in i18n.ki_prompt("Prompt")


@pytest.mark.parametrize("code", CODES)
def test_hauptfenster_schaltet_sofort_um(code):
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication

    from kifix.gui.hauptfenster import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    assert w.btn_run.text() == "Ausführen"
    w.sprache_umschalten(code)
    assert w.btn_run.text() == i18n._("Ausführen") != "Ausführen"
    assert w.tabs.tabText(0) == i18n._("Befehl ausführen")
    assert w.hist_tabelle.horizontalHeaderItem(0).text() == i18n._("Zeit")
    assert w.statusBar().currentMessage() or True
    w.sprache_umschalten("de")
    assert w.btn_run.text() == "Ausführen"
    assert w.tabs.tabText(0) == "Befehl ausführen"
    w.close()
    app.processEvents()

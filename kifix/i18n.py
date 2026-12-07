"""Mehrsprachigkeit: Deutsch (Quelltext), Englisch, Französisch, Italienisch, Spanisch.

Prinzip: Die deutschen Texte im Quelltext sind zugleich die Schlüssel. ``_("Ausführen")`` liefert den Text in der
gerade gewählten Sprache (oder den deutschen Originaltext, wenn es keine Übersetzung gibt). Die Kataloge liegen in
``kifix/sprachen/<code>.py`` als Wörterbuch ``TEXTE = {deutscher Text: Übersetzung}``.

Umschalten im laufenden Betrieb: ``anwenden(wurzel)`` geht durch alle Widgets, Aktionen, Tabs, Tabellenköpfe und
Auswahllisten unterhalb von ``wurzel`` und setzt deren Texte neu. Der deutsche Originaltext wird dabei als
Qt-Property am Objekt gemerkt, damit beliebig oft zwischen den Sprachen gewechselt werden kann.
"""

import importlib
import locale
import os
import re

SPRACHEN = {
    "de": "Deutsch",
    "en": "English",
    "fr": "Français",
    "it": "Italiano",
    "es": "Español",
}

# Name der Sprache für die KI-Anweisung (englisch, damit jedes Modell sie sicher versteht)
_KI_NAMEN = {"de": "German", "en": "English", "fr": "French", "it": "Italian", "es": "Spanish"}

_aktuell = "de"
_katalog = {}
_rueck = None   # übersetzter Text -> deutscher Originaltext (über alle Sprachen), für das Umschalten
_qt_uebersetzer = []


def _lade_katalog(code):
    if code == "de":
        return {}
    try:
        return dict(importlib.import_module(f"kifix.sprachen.{code}").TEXTE)
    except (ImportError, AttributeError):
        return {}


def _rueckwaerts():
    global _rueck
    if _rueck is None:
        _rueck = {}
        for code in SPRACHEN:
            for de, uebersetzt in _lade_katalog(code).items():
                if uebersetzt != de:
                    _rueck.setdefault(uebersetzt, de)
    return _rueck


def aufloesen(wert):
    """Wandelt die Einstellung (»auto« oder ein Sprachcode) in einen unterstützten Sprachcode um."""
    wert = (wert or "auto").strip().lower()
    if wert in SPRACHEN:
        return wert
    umgebung = os.environ.get("KIFIX_SPRACHE", "").strip().lower()   # nur für »auto«: Test-/Debug-Vorgabe
    if umgebung in SPRACHEN:
        return umgebung
    for quelle in (os.environ.get("LC_ALL"), os.environ.get("LC_MESSAGES"), os.environ.get("LANG"),
                   _locale_sprache()):
        code = (quelle or "").lower()[:2]
        if code in SPRACHEN:
            return code
    return "en"


def _locale_sprache():
    try:
        return (locale.getlocale()[0] or "")
    except (ValueError, TypeError):
        return ""


def setze_sprache(code):
    """Stellt die Sprache für ``_()`` um und lädt den Katalog."""
    global _aktuell, _katalog
    _aktuell = code if code in SPRACHEN else "de"
    _katalog = _lade_katalog(_aktuell)
    return _aktuell


def sprache():
    return _aktuell


def _(text, /, **werte):
    """Übersetzt einen deutschen Text; ``{name}``-Platzhalter werden mit ``werte`` gefüllt."""
    uebersetzt = _katalog.get(text, text)
    if werte:
        try:
            return uebersetzt.format(**werte)
        except (KeyError, IndexError, ValueError):
            return text.format(**werte)
    return uebersetzt


def deutsch(text):
    """Der deutsche Originaltext zu einem (evtl. bereits übersetzten) Text."""
    return _rueckwaerts().get(text, text)


def ki_prompt(prompt):
    """Ergänzt einen (deutschen) KI-Prompt um die Anweisung, in der gewählten Sprache zu antworten."""
    if _aktuell == "de":
        return prompt
    name = _KI_NAMEN[_aktuell]
    return (prompt.rstrip() + f"\n\nIMPORTANT: Write every text meant for the user (the \"erklaerung\" and "
            f"\"beschreibung\" fields, or your whole answer in a chat) in {name}, not in German. "
            "JSON keys, shell commands and file names stay unchanged.\n")


# ---------------------------------------------------------------- Umschalten der Oberfläche

_PROP = "kx_de_"


def _setze(obj, name, lesen, schreiben):
    """Übersetzt ein Textmerkmal (``name``) von ``obj``; merkt sich den deutschen Originaltext."""
    try:
        aktuell = lesen()
    except Exception:   # Merkmal nicht vorhanden o. ä.
        return
    if not aktuell or not isinstance(aktuell, str):
        return
    letzte = obj.property(_PROP + name + "_zuletzt")
    original = obj.property(_PROP + name)
    if original is None or aktuell != letzte:
        original = deutsch(aktuell)   # neuer Text (vom Programm gesetzt): Originaltext ermitteln
    neu = _(original)
    if neu != aktuell:
        schreiben(neu)
    obj.setProperty(_PROP + name, original)
    obj.setProperty(_PROP + name + "_zuletzt", neu)


def anwenden(wurzel):
    """Übersetzt ``wurzel`` und alles darunter in die aktuelle Sprache."""
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import (QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit, QPlainTextEdit,
                                 QTabWidget, QTableWidget, QTextEdit, QWidget, QAbstractSpinBox)

    objekte = []
    if isinstance(wurzel, QWidget):
        objekte.append(wurzel)
        objekte.extend(wurzel.findChildren(QWidget))
    objekte.extend(wurzel.findChildren(QAction))
    if isinstance(wurzel, QAction):
        objekte.append(wurzel)

    for o in objekte:
        if isinstance(o, QAction):
            _setze(o, "text", o.text, o.setText)
            _setze(o, "tip", o.toolTip, o.setToolTip)
            continue
        if o.isWindow():
            _setze(o, "titel", o.windowTitle, o.setWindowTitle)
        _setze(o, "tip", o.toolTip, o.setToolTip)
        if isinstance(o, QAbstractButton):
            _setze(o, "text", o.text, o.setText)
        elif isinstance(o, QLabel):
            _setze(o, "text", o.text, o.setText)
        elif isinstance(o, QGroupBox):
            _setze(o, "text", o.title, o.setTitle)
        elif isinstance(o, QLineEdit):
            _setze(o, "platz", o.placeholderText, o.setPlaceholderText)
        elif isinstance(o, (QPlainTextEdit, QTextEdit)):
            _setze(o, "platz", o.placeholderText, o.setPlaceholderText)
        elif isinstance(o, QAbstractSpinBox):
            _setze(o, "suffix", lambda o=o: getattr(o, "suffix", lambda: "")(),
                   lambda t, o=o: o.setSuffix(t))
        if isinstance(o, QTabWidget):
            for i in range(o.count()):
                _setze(o, f"tab{i}", lambda i=i, o=o: o.tabText(i), lambda t, i=i, o=o: o.setTabText(i, t))
                _setze(o, f"tabtip{i}", lambda i=i, o=o: o.tabToolTip(i), lambda t, i=i, o=o: o.setTabToolTip(i, t))
        if isinstance(o, QTableWidget):
            for i in range(o.columnCount()):
                _setze(o, f"kopf{i}",
                       lambda i=i, o=o: (o.horizontalHeaderItem(i).text() if o.horizontalHeaderItem(i) else ""),
                       lambda t, i=i, o=o: o.horizontalHeaderItem(i).setText(t))
        if isinstance(o, QComboBox):
            for i in range(o.count()):
                _setze(o, f"eintrag{i}", lambda i=i, o=o: o.itemText(i), lambda t, i=i, o=o: o.setItemText(i, t))


def qt_standardtexte(app):
    """Lädt die Qt-eigenen Übersetzungen (Schaltflächen wie »Yes«/»Cancel«, Dateidialog) für die aktuelle Sprache."""
    from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator

    for t in _qt_uebersetzer:
        try:
            app.removeTranslator(t)
        except RuntimeError:   # Übersetzer gehörte zu einer inzwischen beendeten QApplication
            pass
    _qt_uebersetzer.clear()
    pfad = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    for name in ("qtbase",):
        t = QTranslator(app)
        if t.load(QLocale(_aktuell), name, "_", pfad):
            app.installTranslator(t)
            _qt_uebersetzer.append(t)


def ist_platzhaltertext(text):
    """Hilfsfunktion für Tests: enthält der Text noch unersetzte Platzhalter?"""
    return bool(re.search(r"\{[a-z_]+\}", text))

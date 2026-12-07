"""Hilfetexte: laden je Sprache (ohne PyQt6).

Die Texte liegen in ``kifix/sprachen/hilfe_<code>.py`` als Liste ``ABSCHNITTE`` aus ``(Anker, Titel, HTML)``.
Fehlt eine Sprache oder ein Abschnitt, wird der deutsche Originaltext verwendet. Die Anker sind in allen Sprachen
gleich, damit Verweise (``<a href="#anker">``) überall funktionieren.
"""

import importlib

from .i18n import SPRACHEN


def _lade(code):
    try:
        return list(importlib.import_module(f"kifix.sprachen.hilfe_{code}").ABSCHNITTE)
    except (ImportError, AttributeError):
        return []


def abschnitte(code):
    """Liste ``[(anker, titel, html), …]`` in der gewünschten Sprache (Rückfall: Deutsch)."""
    deutsch = _lade("de")
    if code == "de" or code not in SPRACHEN:
        return deutsch
    uebersetzt = {anker: (titel, html) for anker, titel, html in _lade(code)}
    return [(anker, *uebersetzt.get(anker, (titel, html))) for anker, titel, html in deutsch]

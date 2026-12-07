"""Aussehen der Oberfläche: feine, helle, klare Blautöne statt Grau – optional ein dunkler Modus.

Der dunkle Modus wird NUR in den Einstellungen umgeschaltet (Config-Schlüssel »dunkelmodus«); er folgt nicht
automatisch dem System. Beide Varianten benutzen den Qt-Stil »Fusion« mit einer eigenen Palette, damit das
Aussehen unabhängig vom Desktop-Theme überall gleich ist.
"""

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

HELL = {
    "fenster": "#eef5fc",        # Fensterhintergrund: ganz zartes Himmelblau
    "flaeche": "#ffffff",        # Eingabefelder, Ausgabe, Listen
    "flaeche2": "#f4f9fe",       # abwechselnde Zeilen, Codekästen
    "knopf": "#e1eefb",          # Schaltflächen, Tabs
    "knopf_hover": "#d2e6f9",
    "rand": "#bcd4ec",
    "text": "#1d2b3a",
    "gedaempft": "#5f7690",      # Hinweistexte (früher »gray«)
    "akzent": "#3b8ad9",
    "auswahl": "#cfe5fb",
    "auswahltext": "#10263b",
    "link": "#1f6fc2",
    "aus": "#9db2c7",            # deaktivierte Elemente
}

DUNKEL = {
    "fenster": "#101a26",
    "flaeche": "#0b131c",
    "flaeche2": "#142232",
    "knopf": "#1b2d42",
    "knopf_hover": "#25415e",
    "rand": "#2b4560",
    "text": "#dbe8f5",
    "gedaempft": "#8aa4bf",
    "akzent": "#5aa9f0",
    "auswahl": "#1f4f80",
    "auswahltext": "#ffffff",
    "link": "#7ec0ff",
    "aus": "#5d768f",
}


def farben(dunkel):
    return DUNKEL if dunkel else HELL


def _palette(f):
    p = QPalette()
    c = QColor
    rollen = {
        QPalette.ColorRole.Window: f["fenster"],
        QPalette.ColorRole.WindowText: f["text"],
        QPalette.ColorRole.Base: f["flaeche"],
        QPalette.ColorRole.AlternateBase: f["flaeche2"],
        QPalette.ColorRole.ToolTipBase: f["flaeche2"],
        QPalette.ColorRole.ToolTipText: f["text"],
        QPalette.ColorRole.Text: f["text"],
        QPalette.ColorRole.Button: f["knopf"],
        QPalette.ColorRole.ButtonText: f["text"],
        QPalette.ColorRole.BrightText: "#ffffff",
        QPalette.ColorRole.Highlight: f["auswahl"],
        QPalette.ColorRole.HighlightedText: f["auswahltext"],
        QPalette.ColorRole.Link: f["link"],
        QPalette.ColorRole.LinkVisited: f["link"],
        QPalette.ColorRole.PlaceholderText: f["gedaempft"],
    }
    akzent = getattr(QPalette.ColorRole, "Accent", None)   # erst ab Qt 6.6
    if akzent is not None:
        rollen[akzent] = f["akzent"]
    for rolle, wert in rollen.items():
        p.setColor(rolle, c(wert))
    for rolle in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, rolle, c(f["aus"]))
    return p


def _stylesheet(f):
    return f"""
QToolTip {{ background: {f['flaeche2']}; color: {f['text']}; border: 1px solid {f['rand']}; padding: 3px; }}
QLabel#gedaempft {{ color: {f['gedaempft']}; }}
QTabWidget::pane {{ border: 1px solid {f['rand']}; top: -1px; }}
QTabBar::tab {{ background: {f['knopf']}; color: {f['text']}; border: 1px solid {f['rand']}; border-bottom: none;
               padding: 5px 14px; margin-right: 2px; border-top-left-radius: 5px; border-top-right-radius: 5px; }}
QTabBar::tab:hover {{ background: {f['knopf_hover']}; }}
QTabBar::tab:selected {{ background: {f['fenster']}; border-bottom: 2px solid {f['akzent']}; }}
QHeaderView::section {{ background: {f['knopf']}; color: {f['text']}; border: none;
                       border-right: 1px solid {f['rand']}; border-bottom: 1px solid {f['rand']}; padding: 4px 6px; }}
QSplitter::handle {{ background: {f['rand']}; }}
QStatusBar {{ background: {f['knopf']}; }}
"""


def design_anwenden(app, dunkel):
    """Setzt Stil, Palette und Stylesheet für die ganze Anwendung (auch zum Umschalten im laufenden Betrieb)."""
    if app is None:
        return
    f = farben(dunkel)
    app.setStyle("Fusion")
    app.setPalette(_palette(f))
    app.setStyleSheet(_stylesheet(f))


def gedaempft(widget):
    """Markiert ein Label als Hinweistext; die Farbe kommt aus dem aktuellen Design (hell oder dunkel)."""
    widget.setObjectName("gedaempft")
    return widget


def ist_dunkel():
    app = QApplication.instance()
    return app is not None and app.palette().color(QPalette.ColorRole.Window).lightness() < 128

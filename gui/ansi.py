"""Darstellung der Terminal-Ausgabe (ANSI-Farben) im Textfeld."""

import re

from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor

from ..konfig import CTRL

ANSI16_DUNKEL = ["#6c7086", "#ff6b6b", "#58d68d", "#f4d03f", "#5dade2", "#c678dd", "#48c9b0", "#d0d0d0",
                 "#8a8a8a", "#ff8787", "#7ee8a8", "#ffe066", "#85c1e9", "#d7a1f5", "#76e0cf", "#ffffff"]


ANSI16_HELL = ["#000000", "#c0392b", "#1e8449", "#9a7d0a", "#1f618d", "#8e44ad", "#117a65", "#555555",
               "#4d4d4d", "#e74c3c", "#27ae60", "#b7950b", "#2874a6", "#9b59b6", "#16a085", "#2c2c2c"]


class AnsiRenderer:
    """Schreibt Terminal-Ausgabe in ein QPlainTextEdit: Farben (SGR), Wagenrücklauf (Fortschrittsbalken
    überschreiben die Zeile), Zeile löschen, Rückschritt. Kein vollwertiger Terminal-Emulator:
    Cursor-Bewegungen über mehrere Zeilen und Vollbild-Programme werden nicht dargestellt."""

    TOKEN = re.compile(
        r"\x1b\[(?P<params>[0-9;?]*)(?P<inter>[ -/]*)(?P<final>[@-~])"
        r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
        r"|\x1b[()][0-9A-Za-z]"
        r"|\x1b[=>78Mc]"
        r"|[\r\n\b]")

    def __init__(self, edit, dunkel):
        self.edit = edit
        self.palette = ANSI16_DUNKEL if dunkel else ANSI16_HELL
        self.reset()

    def reset(self):
        self.col = 0
        self.pending = ""
        self.fg = self.bg = None
        self.bold = self.italic = self.underline = False
        self.fullscreen = False

    # ---------- Eingabe

    def feed(self, text):
        data = self.pending + text
        self.pending = ""
        pos = 0
        for m in self.TOKEN.finditer(data):
            if m.start() > pos:
                self._put(data[pos:m.start()])
            pos = m.end()
            self._token(m)
        rest = data[pos:]
        i = rest.find("\x1b")
        if i == -1:
            if rest:
                self._put(rest)
            return
        if i > 0:
            self._put(rest[:i])
        if len(rest) - i < 64:  # unvollständige Escape-Sequenz: auf den nächsten Block warten
            self.pending = rest[i:]

    def _token(self, m):
        if m.group("final"):
            self._csi(m.group("params"), m.group("final"))
            return
        t = m.group(0)
        if t == "\n":
            self._newline()
        elif t == "\r":
            self.col = 0
        elif t == "\b":
            self.col = max(0, self.col - 1)
        # alles andere (OSC-Titel, Zeichensatz-Umschaltung …) wird ignoriert

    def _csi(self, params, final):
        zahl = int(params) if params.isdigit() else None
        if final == "m":
            self._sgr(params)
        elif final == "K":
            self._erase_line(zahl or 0)
        elif final == "G":
            self.col = max(0, (zahl or 1) - 1)
        elif final == "C":
            self.col += zahl or 1
        elif final == "D":
            self.col = max(0, self.col - (zahl or 1))
        elif final == "h" and params.startswith("?"):
            if {"1049", "1047", "47"} & set(params[1:].split(";")):
                self.fullscreen = True  # Programm schaltet auf den Vollbild-Puffer um

    # ---------- Farben

    def _pal(self, n):
        return self.palette[n]

    def _pal256(self, n):
        if n < 16:
            return self._pal(n)
        if n < 232:
            n -= 16
            stufe = lambda x: 0 if x == 0 else 55 + 40 * x
            return "#%02x%02x%02x" % (stufe(n // 36), stufe((n // 6) % 6), stufe(n % 6))
        if n < 256:
            w = 8 + (n - 232) * 10
            return "#%02x%02x%02x" % (w, w, w)
        return None

    def _sgr(self, params):
        teile = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else [0]
        i = 0
        while i < len(teile):
            n = teile[i]
            if n == 0:
                self.fg = self.bg = None
                self.bold = self.italic = self.underline = False
            elif n == 1:
                self.bold = True
            elif n == 3:
                self.italic = True
            elif n == 4:
                self.underline = True
            elif n == 22:
                self.bold = False
            elif n == 23:
                self.italic = False
            elif n == 24:
                self.underline = False
            elif 30 <= n <= 37:
                self.fg = self._pal(n - 30)
            elif 90 <= n <= 97:
                self.fg = self._pal(n - 90 + 8)
            elif 40 <= n <= 47:
                self.bg = self._pal(n - 40)
            elif 100 <= n <= 107:
                self.bg = self._pal(n - 100 + 8)
            elif n == 39:
                self.fg = None
            elif n == 49:
                self.bg = None
            elif n in (38, 48):
                farbe = None
                if i + 2 < len(teile) and teile[i + 1] == 5:
                    farbe = self._pal256(teile[i + 2])
                    i += 2
                elif i + 4 < len(teile) and teile[i + 1] == 2:
                    r, g, b = (min(255, x) for x in teile[i + 2:i + 5])
                    farbe = "#%02x%02x%02x" % (r, g, b)
                    i += 4
                if n == 38:
                    self.fg = farbe
                else:
                    self.bg = farbe
            i += 1

    def _format(self):
        f = QTextCharFormat()
        if self.fg:
            f.setForeground(QColor(self.fg))
        if self.bg:
            f.setBackground(QColor(self.bg))
        if self.bold:
            f.setFontWeight(700)
        if self.italic:
            f.setFontItalic(True)
        if self.underline:
            f.setFontUnderline(True)
        return f

    # ---------- Schreiben in das Textfeld

    def _letzte_zeile(self):
        cur = QTextCursor(self.edit.document())
        cur.movePosition(QTextCursor.MoveOperation.End)
        block = cur.block()
        return cur, block.position(), block.length() - 1

    def _put(self, s):
        s = CTRL.sub("", s)
        if not s:
            return
        cur, start, laenge = self._letzte_zeile()
        col = min(self.col, laenge)
        cur.setPosition(start + col)
        ueber = min(len(s), laenge - col)  # so viele vorhandene Zeichen werden überschrieben
        if ueber > 0:
            cur.setPosition(start + col + ueber, QTextCursor.MoveMode.KeepAnchor)
        cur.insertText(s, self._format())
        self.col = col + len(s)

    def _newline(self):
        cur, _, _ = self._letzte_zeile()
        cur.insertBlock()
        self.col = 0

    def _erase_line(self, modus):
        cur, start, laenge = self._letzte_zeile()
        col = min(self.col, laenge)
        if modus == 0 and col < laenge:      # bis Zeilenende löschen
            cur.setPosition(start + col)
            cur.setPosition(start + laenge, QTextCursor.MoveMode.KeepAnchor)
            cur.removeSelectedText()
        elif modus == 1 and col > 0:         # bis Cursor löschen
            cur.setPosition(start)
            cur.setPosition(start + col, QTextCursor.MoveMode.KeepAnchor)
            cur.removeSelectedText()
            self.col = 0
        elif modus == 2 and laenge > 0:      # ganze Zeile löschen
            cur.setPosition(start)
            cur.setPosition(start + laenge, QTextCursor.MoveMode.KeepAnchor)
            cur.removeSelectedText()

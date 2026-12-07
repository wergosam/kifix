"""Antworttext der KI als HTML für die Chat-Ansicht."""

import re
from html import escape

from .i18n import _


def _inline_html(text, code_bg):
    """Wandelt einfaches Markdown (**fett**, `Code`) einer Textzeile in sicheres HTML um."""
    t = escape(text)
    t = re.sub(r"`([^`]+)`", lambda m: f'<span style="font-family:monospace; background-color:{code_bg}">'
                                       f'&nbsp;{m.group(1)}&nbsp;</span>', t)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)


def antwort_zu_html(text, code_bg):
    """Codeblöcke (```…```) als abgesetzte Kästen, Listen mit Punkt, Überschriften fett; alles andere als Text."""
    teile, absatz, code, im_code = [], [], [], False

    def absatz_leeren():
        if absatz:
            teile.append("<p style='margin:2px 0'>" + "<br>".join(absatz) + "</p>")
            absatz.clear()

    def code_leeren():
        teile.append(f'<table width="100%" cellspacing="0" cellpadding="6" bgcolor="{code_bg}"><tr><td>'
                     f'<pre style="margin:0; font-family:monospace; white-space:pre-wrap">{escape(chr(10).join(code))}</pre>'
                     f'</td></tr></table>')
        code.clear()

    for zeile in text.split("\n"):
        if zeile.strip().startswith("```"):
            if im_code:
                code_leeren()
                im_code = False
            else:
                absatz_leeren()
                im_code = True
            continue
        if im_code:
            code.append(zeile)
        elif not zeile.strip():
            absatz_leeren()
        elif re.match(r"^\s*([-*•]|\d+[.)])\s+", zeile):
            absatz.append("&nbsp;&nbsp;• " + _inline_html(re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", zeile), code_bg))
        elif zeile.startswith("#"):
            absatz.append("<b>" + _inline_html(zeile.lstrip("# ").strip(), code_bg) + "</b>")
        else:
            absatz.append(_inline_html(zeile, code_bg))
    absatz_leeren()
    if im_code:           # Codeblock noch offen (Antwort wird gerade gestreamt)
        code_leeren()
    return "".join(teile)


def chat_zu_html(eintraege, dunkel):
    code_bg = "#1b2d42" if dunkel else "#e1eefb"
    farbe = {"du": "#5dade2" if dunkel else "#1f618d", "ki": "#58d68d" if dunkel else "#1e8449",
             "fehler": "#ff6b6b" if dunkel else "#c0392b", "info": "#8aa4bf" if dunkel else "#5f7690"}
    teile = []
    for e in eintraege:
        wer, text = e["wer"], e["text"]
        if wer == "du":
            teile.append(f'<p style="margin:6px 0 2px 0"><b style="color:{farbe["du"]}">{_("Du:")}</b> '
                         f'{escape(text).replace(chr(10), "<br>")}</p>')
        elif wer == "ki":
            teile.append(f'<p style="margin:6px 0 0 0"><b style="color:{farbe["ki"]}">{_("KI:")}</b></p>'
                         + antwort_zu_html(text, code_bg))
        elif wer == "fehler":
            teile.append(f'<p style="color:{farbe["fehler"]}">⚠ {escape(text).replace(chr(10), "<br>")}</p>')
        else:
            teile.append(f'<p style="color:{farbe["info"]}"><i>{escape(text)}</i></p>')
    return "".join(teile)

"""Kleine Systemhelfer (Einzelinstanz-Socket, askpass, Systeminfo, Markdown-Export)."""

import json
import os
import socket
from datetime import datetime

from .i18n import _
from .konfig import ASKPASS_PFADE, IPC_PFAD
from .systemprofil import system_profil_text


def ipc_senden(nachricht, timeout=1.5):
    """Schickt eine Nachricht an eine laufende kifix-Instanz (nur Standardbibliothek). True bei Bestätigung."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(IPC_PFAD)
        s.sendall(json.dumps(nachricht).encode("utf-8") + b"\n")
        return s.recv(16).startswith(b"ok")
    except OSError:
        return False
    finally:
        s.close()


def chat_als_markdown(eintraege, titel="kifix-Chat"):
    """Chat (Anzeige-Liste) als Markdown-Text für den Export."""
    teile = [f"# {titel}", "_" + _("Exportiert am {datum}", datum=datetime.now().strftime("%Y-%m-%d %H:%M")) + "_", ""]
    for e in eintraege:
        wer, text = e.get("wer"), str(e.get("text", "")).strip()
        if wer == "du":
            teile += [f"**{_('Du:')}** {text}", ""]
        elif wer == "ki":
            teile += [f"**{_('KI:')}**", "", text, ""]
        elif wer == "info":
            teile += [f"_{text}_", ""]
    return "\n".join(teile).rstrip() + "\n"


def find_askpass():
    for pfad in ASKPASS_PFADE:
        if os.path.exists(pfad):
            return pfad
    return None


def system_info():
    """Beschreibung des Systems für die KI (Distribution, Paketmanager, Desktop, fehlende Werkzeuge)."""
    return system_profil_text()

"""Konstanten, Standardwerte und Konfigurationsdatei."""

import json
import os
import re
import tempfile
from pathlib import Path

VERSION = "1.1.0"


# Einzelinstanz: kifix lauscht auf einem Unix-Socket, den nur der eigene Benutzer erreicht.
IPC_PFAD = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), f"kifix-{os.getuid()}.sock")


CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "kifix"


CONFIG_FILE = CONFIG_DIR / "config.json"


DATA_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "kifix"


DB_FILE = DATA_DIR / "kifix.db"


DEFAULTS = {
    "sprache": "auto",       # "auto" (Systemsprache) oder de, en, fr, it, es
    "backend": "ollama",     # "ollama" (lokal, offline), "anthropic" oder "openai" (OpenAI-kompatibel, z. B. Groq)
    "dunkelmodus": False,    # dunkles Blau statt hellem Blau; nur in den Einstellungen umschaltbar
    "auto_setup": True,      # lokale KI beim Start prüfen und fehlende Teile installieren
    "ollama_update_check": False,  # beim Start nur PRÜFEN, ob eine neue Ollama-Version da ist (Download nur nach Rückfrage)
    "anthropic": {
        "model": "claude-sonnet-5-5",
        "api_key_env": "ANTHROPIC_API_KEY",
        "api_key": "",       # optional; leer = Umgebungsvariable
    },
    "openai": {              # beliebiger OpenAI-kompatibler Online-Dienst (Groq, Mistral, …)
        "name": "Groq",
        "url": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-120b",
        "api_key_env": "GROQ_API_KEY",
        "api_key": "",       # optional; leer = Umgebungsvariable
    },
    "ollama": {
        "url": "http://localhost:11434",
        "model": "qwen2.5-coder:7b",
        "keep_alive": "10m",  # so lange bleibt das Modell nach der letzten Anfrage im Speicher ("-1" = immer)
    },
    "max_zeichen": 4000,
    "timeout": 90,
    "auto_analyse": True,    # bei Fehler automatisch die KI fragen
    "sudo_askpass": True,    # sudo -A mit grafischer Passwortabfrage (nur ohne Terminal-Modus)
    "pty_modus": True,       # Befehle in einem Pseudo-Terminal ausführen (Standard; Ausschalten nur unter »Erweitert«)
    "pty_migriert": False,   # einmaliges Zurücksetzen von pty_modus auf »an« (alte Konfigurationen) ist erledigt
    "historie_nutzen": True,  # frühere Befehle/Erfahrungen der KI als Kontext mitgeben
    "tray": False,            # Symbol im Systemtray; Fenster schließen = im Tray weiterlaufen
    "chat_speichern": True,   # KI-Chats in der lokalen Datenbank speichern (Chat-Verlauf)
    "man_kontext": True,      # Optionsübersicht aus der man-Seite (und Paketinfo) als Kontext mitgeben
    "ausgabe_speichern": True,  # Fehlerausgabe (bereinigt) in der Datenbank speichern
}


ONLINE_ANBIETER = {  # Vorlagen für das Backend »openai« (Modellnamen in den Einstellungen änderbar)
    "Groq": {"url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b",
             "api_key_env": "GROQ_API_KEY"},
    "Mistral": {"url": "https://api.mistral.ai/v1", "model": "mistral-small-latest",
                "api_key_env": "MISTRAL_API_KEY"},
}


SYSTEM_PROMPT = """Du bist ein erfahrener Linux-Kommandozeilen-Experte.
Du bekommst einen fehlgeschlagenen Befehl, seinen Exit-Code, die Ausgabe und Systeminfos.
Analysiere die Ursache und schlage korrigierte oder passende Befehle vor.

Antworte AUSSCHLIESSLICH mit gültigem JSON, ohne Markdown-Codeblock, in genau dieser Form:
{
  "erklaerung": "kurze, verständliche Ursache des Fehlers (Deutsch, 1-3 Sätze)",
  "befehle": [
    {"befehl": "der exakte Shell-Befehl", "beschreibung": "was er tut (Deutsch, kurz)", "riskant": false}
  ]
}

Regeln:
- Höchstens 3 Befehle, der wahrscheinlichste Fix zuerst.
- Passe die Befehle an Distribution und Paketmanager an (z. B. pacman/yay auf Arch/Manjaro).
- Ist die Ursache nicht eindeutig, schlage zuerst diagnostische Befehle vor, statt zu raten.
- Keine Platzhalter wie <datei>, wenn der echte Wert aus dem Kontext bekannt ist.
- Befehle, die bereits erfolglos versucht wurden, nicht wiederholen.
- Wird eine lokale Historie mitgeliefert: Fixes, die laut Historie bei ähnlichen Fehlern geholfen
  haben, bevorzugen (sofern sie zur aktuellen Situation passen), und Befehle, die laut Historie
  NICHT geholfen haben, nicht erneut vorschlagen. Die Historie kann unvollständig sein.
- Im Terminal-Modus sind stdout und stderr gemischt.
- Erfinde nichts: keine Benutzernamen, Pfade, Pakete, Dienste oder Optionen, die nicht im Kontext stehen.
  Jeder Befehl muss direkt zum Fehler passen; ein Befehl, der nichts mit der Ursache zu tun hat, ist falsch.
- Die Beschreibung muss genau zum Befehl passen (pacman gehört zu Arch/Manjaro, apt zu Debian/Ubuntu,
  dnf zu Fedora, zypper zu openSUSE; pacman hat nichts mit RPM zu tun).
- Meldet die Ausgabe »Befehl nicht gefunden«: prüfe zuerst auf Tippfehler und darauf, ob der Befehl zu einer
  anderen Distribution gehört; schlage dann den passenden Befehl dieses Systems vor.
- Schreibe Optionen mit normalem ASCII-Bindestrich (-Syu, --help), nie mit Gedankenstrich (–, —).
- "erklaerung": nur die Ursache, ohne Befehle zu wiederholen; behaupte nichts, was nicht in der Ausgabe steht.
- "riskant": true bei allem, was Daten löscht/überschreibt, Systemdateien, Partitionen,
  Berechtigungen rekursiv oder Pakete entfernt/erzwungen installiert. Ein normales Paket-Update oder eine
  normale Installation ist NICHT riskant.
- Wenn kein sinnvoller Befehl möglich ist, gib "befehle": [] zurück und erkläre warum.
"""


PRUEF_PROMPT = """Du bist ein erfahrener Linux-Kommandozeilen-Experte.
Du bekommst einen Befehl, seinen Exit-Code, die Ausgabe und Systeminfos. Der Befehl hat NICHT unbedingt einen
Fehler verursacht (oft ist der Exit-Code 0). Deine Aufgabe: die Ausgabe verständlich erklären und prüfen, ob etwas
Auffälliges darin steht (Warnungen, ungewöhnliche Werte, unvollständige oder leere Ausgabe, Hinweise auf ein
Problem trotz Exit-Code 0). Steht eine Frage des Nutzers dabei, beantworte vor allem diese.

Antworte AUSSCHLIESSLICH mit gültigem JSON, ohne Markdown-Codeblock, in genau dieser Form:
{
  "erklaerung": "was die Ausgabe bedeutet und ob etwas auffällt (Deutsch, 2-5 Sätze)",
  "befehle": [
    {"befehl": "der exakte Shell-Befehl", "beschreibung": "was er tut (Deutsch, kurz)", "riskant": false}
  ]
}

Regeln:
- Erfinde keinen Fehler: Sieht alles in Ordnung aus, sage das klar und gib \"befehle\": [] zurück.
- Behaupte nichts, was nicht in der Ausgabe steht; Zahlen und Namen nur aus dem Kontext verwenden.
- Befehle sind optional: höchstens 3, nur nützliche Folgebefehle (Vertiefung, Gegenprobe, Behebung einer
  echten Auffälligkeit), der wichtigste zuerst. Keine Platzhalter wie <datei>, wenn der Wert bekannt ist.
- Passe Befehle an Distribution und Paketmanager an (pacman/yay auf Arch/Manjaro, apt auf Debian/Ubuntu,
  dnf auf Fedora, zypper auf openSUSE).
- Schreibe Optionen mit normalem ASCII-Bindestrich (-Syu, --help), nie mit Gedankenstrich (–, —).
- "riskant": true bei allem, was Daten löscht/überschreibt, Systemdateien, Partitionen, Berechtigungen
  rekursiv oder Pakete entfernt/erzwungen installiert.
- Ist stdout und stderr gemischt (Terminal-Modus), unterscheide sie nicht künstlich.
"""


RISKANT = re.compile(
    r"(\brm\s+-[a-zA-Z]*[rf]|\bdd\s+|\bmkfs|\bfdisk|\bparted|\bwipefs|:\(\)\s*\{|"
    r">\s*/dev/|\bchmod\s+-R|\bchown\s+-R|\bpacman\s+(-\w*R|--remove)|"
    r"--noconfirm|\bgit\s+(reset\s+--hard|clean\s+-\w*f)|\bsudo\s+rm\b|\bshred\b|\btruncate\b)"
)


REDACT = [
    (re.compile(r"(?i)\b(password|passwd|passwort|token|secret|api[_-]?key|authorization)(\s*[=:]\s*|\s+)\S+"),
     r"\1\2[ENTFERNT]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"), "[ENTFERNT]"),
    (re.compile(r"://([^:/\s]+):([^@/\s]+)@"), r"://\1:[ENTFERNT]@"),
]


ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][0-9A-Za-z]|\x1b[=>78Mc]")


CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")  # Steuerzeichen außer Tab und Zeilenumbruch


PASSWORT_PROMPT = re.compile(r"(?i)(passwor[dt]|passphrase|kennwort)[^\n]*:\s*$")


RUECKFRAGE_PROMPT = re.compile(r"(?i)(\[\s*[a-z]/[a-z](/[a-z?])?\s*\]|\((y/n|yes/no|j/n|ja/nein)\))\s*[:?]?\s*$")


TERMINALS = [  # (Programm, Optionen vor »Shell -c Befehl«)
    ("konsole", ["--hold", "-e"]), ("gnome-terminal", ["--"]), ("xfce4-terminal", ["--hold", "-x"]),
    ("alacritty", ["--hold", "-e"]), ("kitty", ["--hold"]), ("xterm", ["-hold", "-e"]),
]


SUDO_RE = re.compile(r"(?<![\w./-])sudo(?=\s)(?!\s+-A\b)")


ASKPASS_PFADE = ("/usr/bin/ksshaskpass", "/usr/lib/ssh/ssh-askpass", "/usr/bin/ssh-askpass",
                 "/usr/lib/seahorse/ssh-askpass")


MAX_KEEP = 300_000  # so viele Zeichen Ausgabe werden im Speicher behalten


def load_config():
    cfg = json.loads(json.dumps(DEFAULTS))
    if CONFIG_FILE.exists():
        try:
            user = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cfg
        for key, val in user.items():
            if isinstance(val, dict) and isinstance(cfg.get(key), dict):
                cfg[key].update(val)
            else:
                cfg[key] = val
    if not cfg.get("pty_migriert"):  # früher war die Checkbox im Hauptfenster leicht versehentlich auszuschalten
        cfg["pty_modus"] = True
        cfg["pty_migriert"] = True
    cfg.pop("ollama_auto_update", None)  # alte Einstellung (automatischer Download) gibt es nicht mehr
    cfg.pop("chat", None)  # frühere Sonderauswahl für den Chat: Chat und Analyse nutzen jetzt dieselbe KI
    return cfg


def save_config(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)  # kann einen API-Key enthalten
    os.replace(tmp, CONFIG_FILE)


KEEP_ALIVE_AUSWAHL = [("5 Minuten (Ollama-Standard)", "5m"), ("10 Minuten", "10m"), ("30 Minuten", "30m"),
                      ("2 Stunden", "2h"), ("Immer (bis Ollama beendet wird)", "-1")]


ANTHROPIC_MODELLE = ["claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5"]

"""
kifix – KI-Shell-Assistent (PyQt6)

Führt einen Befehl aus, zeigt Ausgabe und Fehlermeldung live an und lässt bei einem
Fehler eine KI die Ursache erklären und korrigierte Befehle vorschlagen.
Vorschläge lassen sich kopieren, in die Eingabe übernehmen oder direkt ausführen.

Terminal-Modus (PTY): Befehle laufen in einem Pseudo-Terminal – Farben, Rückfragen und
Passwortabfragen (sudo) funktionieren über die Eingabezeile unter der Ausgabe.
Datenbank (SQLite, ~/.local/share/kifix/kifix.db): ausgeführte Befehle, Fehler, KI-Analysen und
ob ein Vorschlag geholfen hat. Die KI bekommt passende frühere Erfahrungen als Kontext mit.

Start:
    kifix                      GUI öffnen
    kifix "sudo pacman -Syu"   GUI mit vorbelegtem Befehl öffnen
    befehl 2>&1 | kifix -      Fehlertext aus stdin im Tab »Fehlertext einfügen« öffnen
    kifix --init bash          Shell-Integration ausgeben (Befehl »fx«, auch zsh/fish)

Benötigt: python-pyqt6  (Arch/Manjaro: sudo pacman -S python-pyqt6) – fehlt es, wird die Installation
angeboten. Die lokale KI (Ollama + Modell) wird beim Start geprüft und bei Bedarf automatisch
eingerichtet (ohne Root nach ~/.local/share/kifix/ollama; Modell einmalig per Download).
Eine neue Ollama-Version wird NIE automatisch geladen: Über den Knopf »Ollama-Update prüfen« (oben rechts
bei den Tabs oder in den Einstellungen) fragt kifix nach der neuesten Version und lädt sie erst nach
Bestätigung herunter. Optional lässt sich in den Einstellungen einschalten, dass beim Start nur geprüft
(nicht geladen) und gefragt wird. Eine systemweite Installation (z. B. /usr/local/bin/ollama) wird nur
nach Rückfrage über pkexec aktualisiert.
Backends: Ollama (lokal), Anthropic (Cloud) oder »OpenAI-kompatibel« (z. B. Groq, Mistral – auch mit
kostenloser Stufe); Auswahl und API-Key in den Einstellungen (Strg+,).
Als Kontext erhält die KI (abschaltbar) eine kompakte Optionsübersicht aus der man-Seite des betroffenen
bzw. besprochenen Programms; das verringert erfundene Optionen.
Ollama bleibt nach einer Anfrage einstellbar lange im Speicher (Einstellungen), im Chat-Tab wird das Modell beim
Öffnen vorgeladen. Backend und Modell lassen sich direkt im Chat-Tab wählen (gilt nur für den Chat).
Nur eine Instanz: weitere Aufrufe (Shell-Befehle »fx«/»fxr«, Tastenkürzel mit »--chat«) werden an das
laufende Fenster weitergereicht. Optional: Symbol im Systemtray; KI-Chats werden gespeichert und lassen sich
als Markdown exportieren.
Tab »KI-Chat«: Chat mit der lokalen KI, um gezielt nach Kommandozeilen-Befehlen zu suchen; Befehle aus
den Antworten lassen sich kopieren, in die Eingabe übernehmen oder direkt ausführen.
Konfiguration: ~/.config/kifix/config.json
"""

from .konfig import VERSION

__version__ = VERSION

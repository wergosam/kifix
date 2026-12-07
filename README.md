# kifix

KI-Shell-Assistent für Linux (PyQt6). Führt einen Befehl aus, zeigt die Ausgabe live an und lässt
bei einem Fehler eine KI die Ursache erklären und korrigierte Befehle vorschlagen. Backends: Ollama (lokal, offline),
Anthropic oder ein OpenAI-kompatibler Dienst (z. B. Groq).

## Screenshots

<p align="center">
  <img src="screenshots/kifix-de.webp" alt="kifix mit deutscher Oberfläche: Fehlermeldung von »sudo apt update«, KI-Analyse mit Vorschlag und KI-Details" width="49%">
  <img src="screenshots/kifix-en.webp" alt="kifix with English interface: error output, AI analysis with a suggested command and live AI details" width="49%">
</p>

Links die deutsche, rechts die englische Oberfläche: oben Befehl und Ausgabe, unten links die KI-Analyse mit Befehlsvorschlägen, unten rechts die KI-Details (live).

## Aussehen (hell / dunkel)

kifix nutzt feine, helle, klare Blautöne statt Grau (Qt-Stil »Fusion« mit eigener Palette, unabhängig vom Desktop-Theme).
Ein dunkler Modus mit dunklen Blautönen lässt sich ausschließlich unter »Einstellungen → Dunkler Modus« aktivieren
(Config-Schlüssel `dunkelmodus`, Standard: aus). Die Umschaltung wirkt sofort als Vorschau, »Abbrechen« stellt das bisherige
Aussehen wieder her. Farben und Palette stehen in `kifix/gui/design.py`.

## Sprachen

kifix gibt es auf Deutsch, Englisch, Französisch, Italienisch und Spanisch. Unter »Einstellungen → Sprache« lässt sich die Sprache wählen; die Oberfläche schaltet sofort um (»Automatisch« nimmt die Systemsprache). Die KI antwortet ebenfalls in der gewählten Sprache. Weitere Sprachen: eine Datei `kifix/sprachen/<code>.py` mit dem Wörterbuch `TEXTE` (deutscher Originaltext → Übersetzung) anlegen und den Code in `kifix/i18n.py` (`SPRACHEN`) eintragen.

## Hilfe

Rechts neben »Einstellungen« gibt es einen Knopf mit Fragezeichen (Taste F1). Er öffnet eine durchsuchbare Hilfe mit
Inhaltsverzeichnis: Bedienung aller Reiter, KI-Analyse, die drei KI-Backends, Installation der lokalen KI (Ollama),
Einrichtung von Online-Diensten und API-Keys, Einstellungen, Shell-Integration, Datenschutz und Problemlösung. Die Hilfe
liegt in allen fünf Sprachen vor und schaltet beim Sprachwechsel sofort um. Die Texte stehen in
`kifix/sprachen/hilfe_<code>.py` (Liste `ABSCHNITTE` aus Anker, Titel und HTML; die Anker sind in allen Sprachen gleich).
Neuer Abschnitt: in `hilfe_de.py` einfügen und in jeder anderen Sprachdatei mit demselben Anker übersetzen –
`tests/test_hilfe.py` prüft Vollständigkeit und Verweise.

## Starten

Aus dem Quellordner:

    python3 kifix.py                      # Oberfläche öffnen
    python3 kifix.py "sudo pacman -Syu"   # mit vorbelegtem Befehl
    python3 -m kifix --version            # gleichwertig zu kifix.py

Beim Start aus dem Quellordner kann Qt die harmlose Warnung »Could not register app ID« ausgeben, weil kein Startmenü-Eintrag installiert ist. kifix blendet sie dann aus; `python3 kifix.py --desktop-eintrag` legt den Eintrag samt Icon unter `~/.local/share` an (dann gibt es auch ein Startmenü-Icon).

`python3 kifix.py --system` zeigt, was kifix über dein System erkannt hat und der KI mitgibt.

Installiert (z. B. über den AUR) heißt der Befehl einfach `kifix`. Shell-Integration (`fx`, `fxr`):

    eval "$(kifix --init bash)"           # in ~/.bashrc; auch zsh und fish

- `fx` öffnet den zuletzt eingegebenen Befehl in kifix (mit Exit-Code und Verzeichnis).
- `fxr <befehl>` führt den Befehl aus; schlägt er fehl, geht die Fehlerausgabe direkt zur Analyse.
- `fxa <befehl>` (bash, zsh) führt den Befehl aus und schickt die gesamte Ausgabe **immer** an kifix, auch bei
  Exit-Code 0. Die KI erklärt die Ausgabe und weist auf Auffälligkeiten hin (Modus »Ausgabe prüfen«).
  Da die Ausgabe dafür mitgeschnitten wird, laufen Programme wie unter einer Pipe (keine Farben, kein Pager).

## Ausgabe prüfen (ohne Fehlermeldung)

Neben der Fehleranalyse kann die KI auch die Ausgabe eines erfolgreichen Befehls erklären und auf
Auffälligkeiten prüfen (Warnungen, ungewöhnliche Werte, leere Ausgabe trotz Exit-Code 0). Dafür gibt es
einen eigenen Prompt (`PRUEF_PROMPT` in `konfig.py`), der keinen Fehler voraussetzt:

- Button **Ausgabe prüfen** unter der Ausgabe; im Feld darunter lässt sich eine Frage stellen
  (»Warum dauert das so lange?«). Ohne Frage wird die Ausgabe allgemein erklärt.
- **KI-Analyse** wechselt bei Exit-Code 0 automatisch in diesen Modus.
- Im Reiter »Fehlertext einfügen« gibt es ebenfalls **Ausgabe prüfen** für beliebigen eingefügten Text.
- Auf der Kommandozeile: `befehl 2>&1 | kifix -` fügt Text ein; `kifix --pruefen --frage "…" --fehler-datei DATEI -- befehl`
  startet die Prüfung direkt.

## Aufbau

    kifix.py              Startskript für den Betrieb aus dem Quellordner
    kifix/
      konfig.py           Konstanten, Standardwerte, config.json
      datenbank.py        SQLite-Verlauf und gespeicherte Chats
      backends.py         Ollama / Anthropic / OpenAI-kompatibel, API-Keys, Antwort-Auswertung
      ollama.py           lokale KI installieren, aktualisieren, starten
      mankontext.py       man-Seiten als Kontext für die KI
      systemprofil.py     erkennt Distribution, Paketmanager, Desktop und fehlende Werkzeuge samt Entwicklungs-Metapaket (Kontext für die KI)
      markdown.py         Antworttext → HTML
      netz.py, system.py  HTTP-Hilfe, Einzelinstanz-Socket, Systeminfo
      shellinit.py        Shell-Integration (bash, zsh, fish)
      hilfe.py            lädt die Hilfetexte (kifix/sprachen/hilfe_<code>.py) je Sprache
      threads.py          Qt-Hintergrund-Threads
      gui/                Hauptfenster, Einstellungen, Hilfedialog, Einrichtungsdialog, Terminal-Darstellung
      cli.py, qtcheck.py  Kommandozeile und PyQt6-Prüfung beim Start
    tests/                pytest-Tests (Fake-Server für Ollama und OpenAI-kompatible Dienste)
    data/                 Icon (kifix.svg) und Startmenü-Eintrag (kifix.desktop)

`backends.py`, `datenbank.py` und die übrigen Module außer `gui/` und `threads.py` brauchen kein PyQt6.

## Tests

    pip install pytest        # bzw. sudo pacman -S python-pytest
    python3 -m pytest

Die Tests laufen ohne Netz (der Fake-Server lauscht nur auf 127.0.0.1) und ohne Bildschirm
(`QT_QPA_PLATFORM=offscreen`). Sie berühren weder `~/.config/kifix` noch `~/.local/share/kifix`.

## Veröffentlichen (AUR)

1. `VERSION` in `kifix/konfig.py` und `pkgver` im `PKGBUILD` erhöhen.
2. Committen, pushen und Tag `vX.Y.Z` auf GitHub setzen.
3. `updpkgsums` und `makepkg --printsrcinfo > .SRCINFO` ausführen, `PKGBUILD` und `.SRCINFO` im AUR-Repository
   committen und pushen.

Lokal probebauen: `makepkg -si` (benötigt das veröffentlichte Tag; zum Testen `source=` auf einen lokalen Tarball stellen).

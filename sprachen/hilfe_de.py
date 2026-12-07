"""Hilfetext (de): Liste von (Anker, Titel, HTML). Die Anker sind in allen Sprachen identisch."""

ABSCHNITTE = [
    ("ueberblick", "Überblick und Schnellstart", """
<p><b>kifix</b> führt einen Shell-Befehl aus, zeigt die Ausgabe live an und lässt bei einem Fehler eine KI die
Ursache erklären und korrigierte Befehle vorschlagen. Die KI kann auch die Ausgabe erfolgreicher Befehle prüfen,
und im KI-Chat beantwortet sie Fragen zu Kommandozeilen-Befehlen.</p>

<h3>Das Fenster</h3>
<ul>
<li><b>Oben</b> vier Reiter: <i>Befehl ausführen</i>, <i>Fehlertext einfügen</i>, <i>Verlauf</i> und <i>KI-Chat</i>.
Neben der Befehlszeile findest du ganz rechts »⚙ Einstellungen« und den Hilfe-Knopf »?« (Taste F1).</li>
<li><b>Unten links</b> »KI-Analyse«: die Ursache in einem Satz und darunter die Befehlsvorschläge als Karten.</li>
<li><b>Unten rechts</b> »KI-Details (live)«: zeigt, was an die KI gesendet wird und was sie antwortet.</li>
<li><b>Statusleiste</b>: Meldungen, eine Aktivitätsanzeige (»KI analysiert … 7 s«) und der Laufbalken.</li>
</ul>

<h3>Schnellstart</h3>
<ol>
<li>Beim ersten Start richtet kifix die lokale KI ein (siehe <a href="#ki-installation">Lokale KI installieren</a>).
Alternativ wählst du in den Einstellungen eine Online-KI und trägst einen API-Key ein
(siehe <a href="#online-ki">Online-KI einrichten</a>).</li>
<li>Gib im Reiter »Befehl ausführen« einen Befehl ein, z. B. <code>sudo pacman -Syu</code>, und drücke Enter.</li>
<li>Endet der Befehl mit einem Fehler, analysiert die KI ihn automatisch. Starte aus den Vorschlägen mit
<i>Ausführen</i> den passenden Befehl – oder übernimm ihn mit <i>In Eingabe übernehmen</i> und passe ihn an.</li>
</ol>
<p>Tipp: Dieser Hilfetext lässt sich mit dem Suchfeld oben durchsuchen; die Liste links springt zu den Abschnitten.</p>
"""),

    ("ausfuehren", "Befehl ausführen", """
<h3>Eingabe und Ordner</h3>
<p>In die Befehlszeile kommt der Befehl wie im Terminal. Beim Tippen schlägt kifix frühere Befehle vor (es genügt
ein Teil des Befehls). <b>Enter</b> oder <i>Ausführen</i> startet, <i>Abbrechen</i> beendet den laufenden Befehl.
Unter »Ordner« legst du das Arbeitsverzeichnis fest (<i>Wählen …</i> öffnet einen Dateidialog).</p>

<h3>Terminal-Modus (PTY)</h3>
<p>Ist »Terminal-Modus (PTY)« <b>an</b> (Standard), läuft der Befehl in einem Pseudo-Terminal:</p>
<ul>
<li>Farben, Rückfragen (»Fortfahren? [J/n]«) und Passwortabfragen funktionieren.</li>
<li>Antworten tippst du in das Feld unter der Ausgabe (Enter sendet). Bei einer Passwortabfrage zeigt das Feld
nur Punkte.</li>
<li><i>Strg+C</i> und <i>Strg+D</i> senden Unterbrechung bzw. Dateiende wie im Terminal.</li>
<li>Standardausgabe und Fehlerausgabe sind gemischt, so wie du sie im Terminal siehst.</li>
</ul>
<p>Ist er <b>aus</b>, wird die Fehlerausgabe (stderr) rot dargestellt und getrennt an die KI übergeben; Eingaben an
das Programm sind dann nicht möglich.</p>

<h3>sudo</h3>
<p>Ohne Terminal-Modus ersetzt kifix <code>sudo</code> durch <code>sudo -A</code> und fragt das Passwort in einem
grafischen Fenster ab. Dafür muss ein Askpass-Programm installiert sein (z. B. <code>ksshaskpass</code>). Im
Terminal-Modus gibst du das Passwort im Eingabefeld unter der Ausgabe ein.</p>

<h3>Die Knöpfe unter der Ausgabe</h3>
<ul>
<li><i>Ausgabe leeren</i> (Strg+L) – leert das Ausgabefeld. Es behält höchstens die letzten 5000 Zeilen.</li>
<li><i>KI-Analyse</i> – analysiert den letzten Befehl (siehe <a href="#analyse">KI-Analyse</a>).</li>
<li><i>Ausgabe prüfen</i> – lässt die KI auch eine erfolgreiche Ausgabe erklären und auf Auffälligkeiten prüfen.</li>
<li><i>In Terminal öffnen</i> – für Vollbild-Programme wie <code>vim</code> oder <code>htop</code>, die in kifix nicht
sinnvoll laufen: Der Befehl startet in Konsole, xterm usw.</li>
</ul>
"""),

    ("analyse", "KI-Analyse und Ausgabe prüfen", """
<h3>Fehleranalyse</h3>
<p>Schlägt ein Befehl fehl (Exit-Code ungleich 0), analysiert die KI ihn automatisch – das lässt sich in den
Einstellungen abschalten (»Bei Fehler automatisch analysieren«). Von Hand startest du die Analyse mit
<i>KI-Analyse</i>. Bei Exit-Code 0 wechselt dieser Knopf automatisch in den Modus »Ausgabe prüfen«.</p>
<p>Das Ergebnis erscheint im Bereich »KI-Analyse«: oben die Ursache in einem Satz, darunter Karten mit
Befehlsvorschlägen und einer kurzen Beschreibung. Jede Karte hat drei Knöpfe:</p>
<ul>
<li><i>Kopieren</i> – legt den Befehl in die Zwischenablage.</li>
<li><i>In Eingabe übernehmen</i> – setzt ihn in die Befehlszeile, damit du ihn anpassen kannst.</li>
<li><i>Ausführen</i> – startet ihn sofort.</li>
</ul>
<p><b>Lies jeden Vorschlag, bevor du ihn ausführst.</b> KI-Antworten können falsch sein. Bei Befehlen, die Daten oder
das System verändern können (etwa <code>rm -rf</code>, <code>dd</code>, <code>mkfs</code>, <code>chmod -R</code>,
<code>pacman -R</code>), fragt kifix vor dem Ausführen noch einmal nach.</p>

<h3>Weitere Funktionen</h3>
<ul>
<li><b>Bewährt:</b> Hat ein Vorschlag laut deiner lokalen Datenbank schon einmal mit Exit-Code 0 geendet, wird er
entsprechend markiert.</li>
<li><b>Ketten:</b> Schlägt ein Vorschlag selbst fehl, analysiert die KI erneut und kennt die bereits erfolglosen
Versuche, wiederholt sie also nicht.</li>
<li><b>Falscher Paketmanager:</b> Tippst du z. B. <code>apt</code> unter Arch, erkennt kifix das selbst und nennt
den richtigen Befehl, ganz ohne KI-Anfrage.</li>
<li><b>Ausgabe prüfen:</b> erklärt die Ausgabe eines erfolgreichen Befehls und weist auf Warnungen oder
ungewöhnliche Werte hin. Im Feld darunter kannst du eine Frage stellen (»Warum dauert das so lange?«); ohne Frage
wird die Ausgabe allgemein erklärt.</li>
<li><b>KI-Details (live):</b> zeigt Backend, Modell, die gesendete Nachricht, den System-Prompt und den Rohtext der
Antwort samt Dauer – nützlich, um zu sehen, was die KI wirklich erhält.</li>
</ul>
<p>Die KI antwortet in der Sprache, die du unter »Einstellungen → Sprache« gewählt hast.</p>
"""),

    ("fehlertext", "Fehlertext einfügen und Verlauf", """
<h3>Fehlertext einfügen</h3>
<p>Für Fehlermeldungen aus einem anderen Terminal oder einem Log: Optional den auslösenden Befehl eintragen, die
Meldung einfügen (<i>Aus Zwischenablage einfügen</i> oder Strg+V) und auf <i>Analysieren</i> klicken. <i>Ausgabe
prüfen</i> behandelt den Text stattdessen als normale Ausgabe; eine Frage im untersten Feld gilt nur dafür.</p>

<h3>Verlauf</h3>
<p>kifix merkt sich ausgeführte Befehle in einer lokalen Datenbank (SQLite). Im Reiter »Verlauf« kannst du
darin suchen (Befehle, Fehlermeldungen und Erklärungen), einen Eintrag mit Doppelklick oder <i>In Eingabe
übernehmen</i> erneut verwenden und mit <i>Eintrag löschen</i> bzw. <i>Alles löschen …</i> aufräumen.</p>
<p>Die Spalte »Behoben durch« zeigt den Befehl, der ein Problem schließlich gelöst hat. Auf diese Erfahrung greift
die KI zurück, wenn ein ähnlicher Fehler wieder auftritt (Einstellung »Befehls-Historie … als Kontext mitgeben«).
Gespeichert wird nur ein bereinigter Auszug der Fehlerausgabe, und nur wenn »Fehlerausgabe in der Datenbank
speichern« an ist.</p>
"""),

    ("chat", "KI-Chat", """
<p>Im Reiter »KI-Chat« stellst du Fragen zu Kommandozeilen-Befehlen, z. B. »Wie finde ich alle Dateien über 1 GB in
meinem Home-Verzeichnis?« oder »Welcher Prozess belegt Port 8080?«. Enter sendet die Frage; die Antwort erscheint
live. Chat und Fehleranalyse nutzen dieselbe KI (unter der Eingabezeile steht, welche).</p>
<ul>
<li>Befehle aus den Antworten erscheinen unten als Karten zum <i>Kopieren</i>, <i>Übernehmen</i> oder
<i>Ausführen</i> – wie bei der Fehleranalyse.</li>
<li>Der Chat merkt sich den bisherigen Verlauf, die KI versteht also Rückfragen. <i>Neuer Chat</i> beginnt von vorn.</li>
<li><i>Verlauf …</i> öffnet gespeicherte Chats (wieder öffnen, exportieren, löschen). Gespeichert wird nur, wenn
»KI-Chats speichern« in den Einstellungen an ist.</li>
<li><i>Exportieren …</i> speichert den aktuellen Chat als Markdown-Datei.</li>
<li>Mit der lokalen KI wird das Modell beim Öffnen des Reiters vorgeladen, damit die erste Antwort schneller kommt.</li>
</ul>
"""),

    ("ki-wahl", "Welche KI? Die drei Backends", """
<p>kifix kann mit drei Arten von KI arbeiten. Die Auswahl triffst du unter »Einstellungen → KI-Backend«.</p>
<table border="1" cellspacing="0" cellpadding="5">
<tr><th>Backend</th><th>Vorteile</th><th>Nachteile</th></tr>
<tr><td><b>Ollama (lokal)</b> – Standard</td>
<td>Läuft auf deinem Rechner, auch offline. Es verlassen keine Daten den Rechner. Kostenlos, kein Konto nötig.</td>
<td>Einmalig mehrere GB Download. Braucht RAM und Rechenzeit; kleine Modelle sind weniger zuverlässig.</td></tr>
<tr><td><b>Anthropic (Cloud)</b></td>
<td>Sehr gute Antworten, schnell, kein Speicherbedarf.</td>
<td>Internet und API-Key nötig; Nutzung wird abgerechnet. Daten gehen (bereinigt) an den Dienst.</td></tr>
<tr><td><b>Online-KI, OpenAI-kompatibel</b> (Groq, Mistral, eigener Anbieter)</td>
<td>Schnell, oft mit kostenlosem Kontingent; viele Anbieter nutzbar.</td>
<td>Internet und API-Key nötig; Limits des Dienstes; Daten gehen (bereinigt) an den Dienst.</td></tr>
</table>
<p>Faustregel: Für sensible Umgebungen und Offline-Betrieb <b>Ollama</b>, für die besten Antworten ein
<b>Cloud-Dienst</b>. Findet kifix bei einem Online-Backend keinen API-Key, weicht es automatisch auf die lokale KI aus
(sofern eingerichtet). Details: <a href="#ki-installation">Lokale KI installieren</a>,
<a href="#online-ki">Online-KI einrichten</a>, <a href="#datenschutz">Datenschutz</a>.</p>
"""),

    ("ki-installation", "Lokale KI installieren (Ollama)", """
<p>Die lokale KI besteht aus zwei Teilen: <b>Ollama</b> (das Programm, das Modelle ausführt) und einem
<b>Sprachmodell</b> (Standard: <code>qwen2.5-coder:7b</code>). kifix kann beides selbst einrichten – ohne
Administratorrechte.</p>

<h3>Voraussetzungen</h3>
<ul>
<li>Internetverbindung <b>nur für die Einrichtung</b>; danach funktioniert kifix auch offline.</li>
<li>Speicherplatz: das Modell belegt mehrere GB, Ollama selbst einige hundert MB.</li>
<li>Arbeitsspeicher: Als Faustregel sind für ein 7B-Modell etwa 8 GB RAM sinnvoll. Auf schwächeren Rechnern
nimmst du ein kleineres Modell (siehe unten).</li>
<li>Die Programme <code>tar</code> und <code>zstd</code> (Arch: <code>sudo pacman -S zstd</code>) zum Entpacken.
Die Architektur muss x86_64 oder arm64 sein.</li>
</ul>

<h3>Automatische Einrichtung</h3>
<p>Ist die Einstellung »Lokale KI beim Start prüfen und fehlende Teile automatisch installieren« an (Standard) und
»Ollama (lokal)« gewählt, prüft kifix beim Start, ob alles bereit ist. Falls nicht, öffnet sich der Dialog
»Lokale KI einrichten« mit Fortschrittsbalken und Protokoll. Er erledigt der Reihe nach:</p>
<ol>
<li><b>Ollama suchen.</b> Ist <code>ollama</code> schon installiert, wird es verwendet.</li>
<li><b>Ollama herunterladen</b>, falls es fehlt – nach <code>~/.local/share/kifix/ollama</code>, ohne Root-Rechte.</li>
<li><b>Server starten</b> (<code>ollama serve</code> im Hintergrund). Ein zu alter laufender Server wird neu
gestartet.</li>
<li><b>Modell laden</b>: einmaliger Download von mehreren GB, mit Fortschrittsanzeige. Das kann je nach Leitung
dauern; du kannst jederzeit abbrechen und später weitermachen.</li>
<li><b>Modell aufwärmen</b>, d. h. in den Arbeitsspeicher laden, damit die erste Antwort schneller kommt.</li>
</ol>
<p>Am Ende steht »Lokale KI bereit«. Der Dialog schließt sich dann von selbst.</p>

<h3>Manuell anstoßen</h3>
<p><b>Einstellungen → »Lokale KI jetzt prüfen / installieren …«</b> startet denselben Ablauf jederzeit, auch wenn die
automatische Prüfung abgeschaltet ist – und übernimmt dabei Änderungen, die du im Dialog gerade gemacht hast (z. B.
ein anderes Modell), noch bevor du speicherst.</p>

<h3>Anderes Modell wählen</h3>
<p>Trage den Namen in den Einstellungen unter »Ollama-Modell« ein und starte »Lokale KI jetzt prüfen / installieren …«,
damit es geladen wird. Alternativ im Terminal:</p>
<pre>ollama pull qwen2.5-coder:3b</pre>
<p>Kleinere Modelle (z. B. <code>qwen2.5-coder:3b</code>) laufen auf schwächeren Rechnern schneller, größere
antworten meist zuverlässiger. Modelle anzeigen: <code>ollama list</code>, entfernen:
<code>ollama rm &lt;Modell&gt;</code>.</p>

<h3>Ollama systemweit installieren (optional)</h3>
<p>Wer Ollama lieber systemweit als Dienst betreibt, nutzt das offizielle Skript (braucht <code>curl</code> und
Administratorrechte):</p>
<pre>curl -fsSL https://ollama.com/install.sh | sh</pre>
<p>kifix erkennt diese Installation und nutzt sie. Eine systemweite Installation aktualisiert kifix nicht von selbst:
Ist sie für aktuelle Modelle zu alt, bietet der Einrichtungsdialog den Knopf »Ollama jetzt aktualisieren
(Administratorrechte) …« an (nach Rückfrage; nötig ist <code>pkexec</code>).</p>

<h3>Aktualisieren</h3>
<p>»Ollama-Update prüfen …« in den Einstellungen fragt nach der neuesten Version. Geladen wird <b>nie
automatisch</b>, sondern erst nach deiner Bestätigung. Mit »Beim Start prüfen, ob eine neue Ollama-Version
verfügbar ist« fragt kifix bei jedem Start nach – ebenfalls nur als Rückfrage. Aktuelle Modelle brauchen eine
neuere Ollama-Version (derzeit mindestens 0.40); ist sie älter, steht ein Hinweis im Protokoll.</p>

<h3>Entfernter Ollama-Server</h3>
<p>Läuft Ollama auf einem anderen Rechner, trage die Adresse unter »Ollama-URL« ein (Standard
<code>http://localhost:11434</code>). Entfernte Server startet oder aktualisiert kifix nicht – das bleibt dir überlassen.</p>

<h3>Läuft es?</h3>
<pre>ollama list
curl http://localhost:11434/api/version</pre>
<p>Die erste Zeile zeigt die installierten Modelle, die zweite die Version des laufenden Servers. Bei Problemen
siehe <a href="#probleme">Problemlösung</a>.</p>
"""),

    ("online-ki", "Online-KI einrichten (Anthropic, Groq, Mistral …)", """
<h3>API-Key besorgen</h3>
<p>Für jeden Online-Dienst brauchst du ein Konto beim Anbieter und dort einen <b>API-Key</b> (eine lange Zeichenfolge).
Er ist dein Zugang – gib ihn nicht weiter und veröffentliche ihn nicht.</p>

<h3>Anthropic (Cloud)</h3>
<ol>
<li>Einstellungen → KI-Backend: <b>Anthropic (Cloud)</b>.</li>
<li><b>Anthropic-Modell</b>: Standard ist <code>claude-sonnet-5-5</code>; ein anderes Modell trägst du hier ein.</li>
<li>Den Key entweder in das Feld <b>API-Key (optional)</b> eintragen <i>oder</i> in der Umgebungsvariablen ablegen,
deren Name unter »Variable für API-Key« steht (Standard <code>ANTHROPIC_API_KEY</code>).</li>
</ol>

<h3>Online-KI, OpenAI-kompatibel</h3>
<ol>
<li>Einstellungen → KI-Backend: <b>Online-KI, OpenAI-kompatibel</b>.</li>
<li><b>Online-Anbieter</b>: <i>Groq</i> oder <i>Mistral</i> füllen URL, Modell und Variablenname vorbereitet aus.
Für andere Dienste wählst du »Eigener Anbieter« und trägst die URL der OpenAI-kompatiblen Schnittstelle selbst ein
(z. B. <code>https://api.groq.com/openai/v1</code>).</li>
<li>Key in »API-Key (Online, optional)« eintragen oder per Umgebungsvariable bereitstellen
(<code>GROQ_API_KEY</code>, <code>MISTRAL_API_KEY</code> bzw. den Namen unter »Key-Variable (Online)«).</li>
<li><b>Modelle abrufen …</b> fragt beim Dienst ab, welche Modelle verfügbar sind, und lässt dich eines wählen
(braucht den Key). Du kannst den Modellnamen auch von Hand eintragen.</li>
</ol>

<h3>Wo wird der Key gespeichert?</h3>
<ul>
<li>Ist das Python-Paket <code>keyring</code> installiert (Arch: <code>sudo pacman -S python-keyring</code>, danach
kifix neu starten), landet der Key im <b>Passwortspeicher</b> (z. B. KDE Wallet).</li>
<li>Sonst steht er im Klartext in <code>~/.config/kifix/config.json</code> (nur für dich lesbar, Rechte 600).
kifix weist dich beim Speichern darauf hin.</li>
<li>Bei Umgebungsvariablen musst du sicherstellen, dass kifix sie erbt – aus dem Startmenü gestartete Programme
sehen Variablen aus <code>~/.bashrc</code> oft nicht. Dann ist das Feld im Dialog der einfachere Weg.</li>
<li>»Gespeicherte API-Keys aus dem Passwortspeicher löschen« entfernt die abgelegten Keys wieder.</li>
</ul>

<h3>Hinweise</h3>
<ul>
<li>Meldet der Dienst, dass sein Limit erreicht ist, warte etwas oder wechsle auf die lokale KI.</li>
<li>Bei Online-Diensten verlassen (bereinigte) Befehle und Ausgaben deinen Rechner – siehe
<a href="#datenschutz">Datenschutz</a>.</li>
</ul>
"""),

    ("einstellungen", "Einstellungen im Detail", """
<p>Öffnen: Knopf »⚙ Einstellungen« oder <b>Strg+,</b>. Mit <i>Speichern</i> werden die Änderungen übernommen und in
<code>~/.config/kifix/config.json</code> abgelegt. Nur die Sprache wirkt sofort als Vorschau; <i>Abbrechen</i> stellt
die vorherige wieder her.</p>

<h3>Allgemein</h3>
<ul>
<li><b>Sprache</b> – Deutsch, English, Français, Italiano, Español oder »Automatisch« (Systemsprache). Die KI antwortet
ebenfalls in dieser Sprache.</li>
<li><b>KI-Backend</b> – siehe <a href="#ki-wahl">Welche KI?</a>. Die Felder der nicht gewählten Backends sind ausgegraut.</li>
</ul>

<h3>Ollama (lokal)</h3>
<ul>
<li><b>Ollama-URL</b> und <b>Ollama-Modell</b> – Adresse des Servers und Name des Modells.</li>
<li><b>Modell im Speicher halten</b> – so lange bleibt das Modell nach der letzten Anfrage im Arbeitsspeicher
(5 Minuten bis »Immer«). Länger bedeutet schnellere Folgeantworten, aber dauerhaft belegten RAM.</li>
<li><b>Lokale KI beim Start prüfen …</b>, <b>Beim Start prüfen, ob eine neue Ollama-Version verfügbar ist</b>, die
Knöpfe <b>Lokale KI jetzt prüfen / installieren …</b> und <b>Ollama-Update prüfen …</b> – siehe
<a href="#ki-installation">Lokale KI installieren</a>.</li>
</ul>

<h3>Anfragen an die KI</h3>
<ul>
<li><b>Max. Fehlertext an KI</b> – wie viele Zeichen der Ausgabe höchstens gesendet werden (Standard 4000). Mehr
Text gibt mehr Kontext, kostet bei Online-Diensten aber mehr und dauert länger.</li>
<li><b>Zeitlimit KI-Anfrage</b> – nach dieser Zeit (Standard 90 s) bricht kifix ab. Langsame lokale Modelle brauchen
manchmal mehr.</li>
<li><b>Bei Fehler automatisch analysieren</b> – startet die Analyse ohne Klick.</li>
<li><b>Befehls-Historie der KI als Kontext mitgeben</b> – die letzten Befehle und Erfahrungen aus ähnlichen
Fehlern gehen (bereinigt) an die KI.</li>
<li><b>Optionsübersicht aus der man-Seite als Kontext mitgeben</b> – ein kurzer Auszug der Optionen des betroffenen
Programms (bei Arch auch Paket und Version). Das verringert erfundene Optionen, verlängert aber die Anfrage etwas.</li>
</ul>

<h3>Ausführen</h3>
<ul>
<li><b>Terminal-Modus (PTY)</b> – siehe <a href="#ausfuehren">Befehl ausführen</a>.</li>
<li><b>sudo mit grafischer Passwortabfrage</b> – nur ohne Terminal-Modus; ausgegraut, wenn kein Askpass-Programm
gefunden wurde.</li>
</ul>

<h3>Speichern und Anzeige</h3>
<ul>
<li><b>Fehlerausgabe in der Datenbank speichern</b> – ohne sie kann die KI ähnliche Fehler nicht wiedererkennen.</li>
<li><b>KI-Chats speichern</b> – legt Chats für den Chat-Verlauf ab.</li>
<li><b>Symbol im Systemtray anzeigen</b> – Schließen des Fensters lässt kifix im Tray weiterlaufen; Rechtsklick auf das
Symbol → »kifix öffnen«, »KI-Chat öffnen« oder »Beenden« (auch Strg+Q).</li>
<li><b>Dunkler Modus</b> – schaltet die Oberfläche von den hellen auf dunkle Blautöne um. Der Modus lässt sich nur hier in den Einstellungen ändern; die Änderung ist sofort sichtbar, »Abbrechen« stellt sie zurück.</li>
</ul>
"""),

    ("shell", "Shell-Integration, Kommandozeile und Tastenkürzel", """
<h3>Shell-Integration (fx, fxr, fxa)</h3>
<p>Mit der Shell-Integration holst du Befehle aus deinem normalen Terminal direkt in kifix. Eintragen (einmalig):</p>
<pre>eval "$(kifix --init bash)"       # in ~/.bashrc
eval "$(kifix --init zsh)"        # in ~/.zshrc
kifix --init fish | source        # in ~/.config/fish/config.fish</pre>
<p>Danach stehen diese Befehle bereit (<code>fxa</code> nur in bash und zsh):</p>
<ul>
<li><code>fx</code> – öffnet den zuletzt eingegebenen Befehl in kifix, samt Exit-Code und Verzeichnis.</li>
<li><code>fxr &lt;Befehl&gt;</code> – führt den Befehl aus; schlägt er fehl, geht die Fehlerausgabe zur Analyse an kifix.</li>
<li><code>fxa &lt;Befehl&gt;</code> – führt den Befehl aus und schickt die Ausgabe <b>immer</b> an kifix (Modus »Ausgabe
prüfen«). Weil die Ausgabe dafür mitgeschnitten wird, laufen Programme wie unter einer Pipe: ohne Farben und Pager.</li>
</ul>

<h3>Kommandozeile</h3>
<pre>kifix                                 # Oberfläche öffnen
kifix "sudo pacman -Syu"              # mit vorbelegtem Befehl
befehl 2>&amp;1 | kifix -                 # Text von stdin einfügen
kifix --pruefen --frage "…" --fehler-datei DATEI -- befehl
kifix --system                        # zeigt, was kifix über dein System erkannt hat
kifix --chat                          # Fenster zeigen und KI-Chat öffnen
kifix --anzeigen                      # laufendes Fenster nach vorn holen
kifix --desktop-eintrag               # Startmenü-Eintrag samt Icon anlegen
kifix --version</pre>
<p>Beim Start aus dem Quellordner heißt der Aufruf <code>python3 kifix.py</code>. Es läuft immer nur ein Fenster;
weitere Aufrufe reichen ihre Befehle an das laufende weiter (<code>--neue-instanz</code> verhindert das).
<code>kifix --chat</code> eignet sich als Tastenkürzel des Desktops, um den Chat von überall zu öffnen.</p>

<h3>Tastenkürzel im Fenster</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><b>Enter</b></td><td>Befehl ausführen / Frage senden</td></tr>
<tr><td><b>Strg+,</b></td><td>Einstellungen</td></tr>
<tr><td><b>F1</b></td><td>Diese Hilfe</td></tr>
<tr><td><b>Strg+L</b></td><td>Ausgabe leeren</td></tr>
<tr><td><b>Strg+Q</b></td><td>kifix beenden (auch wenn es im Tray weiterläuft)</td></tr>
</table>
"""),

    ("datenschutz", "Datenschutz, Sicherheit und Dateien", """
<h3>Was geht an die KI?</h3>
<p>Bei jeder Anfrage sendet kifix an das gewählte Backend:</p>
<ul>
<li>den Befehl, den Exit-Code und die Ausgabe (höchstens »Max. Fehlertext an KI« Zeichen),</li>
<li>Systeminformationen (Distribution, Paketmanager, Desktop, fehlende Werkzeuge – ansehen mit
<code>kifix --system</code>),</li>
<li>wenn eingeschaltet: frühere Befehle und Erfahrungen aus der Datenbank sowie einen Auszug der man-Seite,</li>
<li>im Chat: deine Fragen und den bisherigen Chat-Verlauf.</li>
</ul>
<p>Was genau gesendet wird, siehst du jederzeit im Bereich »KI-Details (live)«.</p>

<h3>Bereinigung</h3>
<p>Vor dem Senden entfernt kifix Passwörter, Tokens, bekannte Key-Formate und Zugangsdaten in URLs
(<code>https://benutzer:passwort@…</code>). Das ist <b>keine Garantie</b> – Ausgaben können trotzdem Namen,
Pfade oder Hostnamen enthalten. Für sensible Umgebungen nimm die lokale KI: Dann verlässt nichts deinen Rechner.</p>

<h3>Sicherheit</h3>
<ul>
<li>kifix führt Befehle nur aus, wenn du es auslöst. KI-Vorschläge werden nie automatisch gestartet.</li>
<li>Riskante Befehle (Löschen, Formatieren, rekursives chmod/chown …) verlangen eine zusätzliche Bestätigung. Die
Erkennung ist eine Hilfe, kein Schutz vor allem – prüfe Vorschläge selbst.</li>
<li>Die Konfigurationsdatei ist nur für dich lesbar, weil sie einen API-Key enthalten kann.</li>
</ul>

<h3>Wo liegen die Dateien?</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><code>~/.config/kifix/config.json</code></td><td>Einstellungen (evtl. API-Key im Klartext)</td></tr>
<tr><td><code>~/.local/share/kifix/kifix.db</code></td><td>Verlauf, Erfahrungen und gespeicherte Chats</td></tr>
<tr><td><code>~/.local/share/kifix/ollama/</code></td><td>von kifix installiertes Ollama</td></tr>
<tr><td><code>~/.local/share/kifix/ollama.log</code></td><td>Protokoll des von kifix gestarteten Ollama-Servers</td></tr>
<tr><td><code>~/.ollama/models</code></td><td>heruntergeladene Modelle (Standardort von Ollama)</td></tr>
</table>
<p>Zum Zurücksetzen beendest du kifix und löschst die jeweilige Datei bzw. den Ordner.</p>
"""),

    ("probleme", "Problemlösung", """
<h3>Lokale KI</h3>
<ul>
<li><b>»Lokale KI nicht eingerichtet – siehe Einstellungen«:</b> Einstellungen → »Lokale KI jetzt prüfen / installieren …«
und das Protokoll lesen.</li>
<li><b>Download scheitert / »keine Internetverbindung«:</b> Verbindung und Proxy prüfen. Ein abgebrochener Modell-Download
kann einfach erneut gestartet werden.</li>
<li><b>»Zum Entpacken fehlt zstd« oder »tar fehlt«:</b> Paket nachinstallieren (Arch: <code>sudo pacman -S zstd</code>).</li>
<li><b>»Ollama-Server startet nicht«:</b> Die Datei <code>~/.local/share/kifix/ollama.log</code> nennt den Grund. Häufig
belegt ein anderer Prozess den Port 11434 oder der Speicher reicht nicht.</li>
<li><b>»Neuere Version nötig« bei systemweitem Ollama:</b> im Einrichtungsdialog »Ollama jetzt aktualisieren
(Administratorrechte) …« wählen, oder im Terminal
<code>curl -fsSL https://ollama.com/install.sh | sh</code> und <code>sudo systemctl restart ollama</code>.</li>
<li><b>Antworten kommen langsam:</b> Die erste Anfrage lädt das Modell in den Speicher und dauert länger. Hilfreich:
größere Zeitspanne bei »Modell im Speicher halten«, ein kleineres Modell oder ein Cloud-Backend. Reicht das
Zeitlimit nicht, erhöhe es in den Einstellungen.</li>
<li><b>Die KI erfindet Optionen:</b> kleine Modelle tun das gelegentlich. Lass die man-Seiten-Option an und
prüfe Vorschläge mit <code>befehl --help</code>.</li>
</ul>

<h3>Online-KI</h3>
<ul>
<li><b>»Kein API-Key gefunden«:</b> Key im Dialog eintragen oder sicherstellen, dass die Umgebungsvariable beim Start
von kifix gesetzt ist. Ohne Key nimmt kifix automatisch die lokale KI.</li>
<li><b>»Limit erreicht« oder Fehler 401/429:</b> Key bzw. Guthaben prüfen, später erneut versuchen oder
das Backend wechseln.</li>
<li><b>Modellname unbekannt:</b> <i>Modelle abrufen …</i> zeigt, was der Dienst aktuell anbietet.</li>
</ul>

<h3>Sonstiges</h3>
<ul>
<li><b>»Could not register app ID«</b> beim Start aus dem Quellordner: harmlos; <code>python3 kifix.py
--desktop-eintrag</code> legt einen Startmenü-Eintrag an.</li>
<li><b>Das Fenster ist verschwunden:</b> Wahrscheinlich läuft kifix im Tray weiter – Klick auf das Symbol. Zum Beenden
Strg+Q.</li>
<li><b>sudo fragt nach keinem Passwort / hängt:</b> Entweder den Terminal-Modus einschalten und das Passwort im Feld
unter der Ausgabe eingeben, oder ein Askpass-Programm installieren (z. B. <code>ksshaskpass</code>).</li>
<li><b>Ein Programm läuft nicht richtig in kifix</b> (Vollbild, Pager): <i>In Terminal öffnen</i> benutzen.</li>
<li><b>Der Verlauf ist leer:</b> Prüfe, ob die Datenbank verfügbar ist (die Meldung steht im Reiter »Verlauf«) und
ob die Einstellungen das Speichern erlauben.</li>
</ul>
<p>Weitere Hilfe, Quelltext und Fehlerberichte gibt es im Projekt-Repository (siehe README).</p>
"""),
]

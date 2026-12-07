"""SQLite-Verlauf: Befehle, Fehler, KI-Analysen und gespeicherte Chats."""

import os
import re
import shlex
import sqlite3
from datetime import datetime

from .backends import redact, tail
from .konfig import ANSI, CTRL, DB_FILE

MAX_EINTRAEGE = 5000   # darüber hinaus werden die ältesten Einträge automatisch gelöscht


AUSGABE_MAX = 2000     # so viele Zeichen Fehlerausgabe werden pro Befehl gespeichert


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS befehle (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    zeit        TEXT    NOT NULL,
    befehl      TEXT    NOT NULL,
    programm    TEXT    NOT NULL DEFAULT '',
    verzeichnis TEXT    NOT NULL DEFAULT '',
    exit_code   INTEGER,
    ausgabe     TEXT    NOT NULL DEFAULT '',
    signatur    TEXT    NOT NULL DEFAULT '',
    erklaerung  TEXT    NOT NULL DEFAULT '',
    modus       TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_befehle_programm ON befehle(programm);
CREATE INDEX IF NOT EXISTS idx_befehle_signatur ON befehle(signatur);
CREATE TABLE IF NOT EXISTS vorschlaege (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    befehl_id    INTEGER NOT NULL REFERENCES befehle(id) ON DELETE CASCADE,
    nr           INTEGER NOT NULL,
    befehl       TEXT    NOT NULL,
    beschreibung TEXT    NOT NULL DEFAULT '',
    riskant      INTEGER NOT NULL DEFAULT 0,
    ausgefuehrt  INTEGER NOT NULL DEFAULT 0,
    exit_code    INTEGER,
    erfolgreich  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_vorschlaege_befehl ON vorschlaege(befehl_id);
CREATE TABLE IF NOT EXISTS chats (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    zeit   TEXT NOT NULL,
    titel  TEXT NOT NULL DEFAULT '',
    inhalt TEXT NOT NULL DEFAULT ''
);
"""


MAX_CHATS = 200   # darüber hinaus werden die ältesten gespeicherten Chats gelöscht


WRAPPER = ("sudo", "doas", "pkexec", "env", "time", "nohup", "nice", "command", "exec")


FEHLERWOERTER = re.compile(r"(?i)error|fehler|failed|cannot|can't|no such|not found|denied|unable|invalid|"
                           r"fatal|warning|konnte|nicht|unbekannt|verweigert")


def programm_von(befehl):
    """Das eigentliche Programm eines Befehls (ohne sudo, Variablenzuweisungen und Optionen)."""
    try:
        teile = shlex.split(befehl)
    except ValueError:
        teile = befehl.split()
    ueberspringen = False
    for t in teile:
        if ueberspringen:
            ueberspringen = False
            continue
        if t in WRAPPER or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            continue
        if t in ("-u", "-g", "-p", "-C", "-D", "-R", "-T", "-U"):
            ueberspringen = True  # Option von sudo mit Argument
            continue
        if t.startswith("-"):
            continue
        return os.path.basename(t)
    return ""


def fehler_signatur(text):
    """Normalisierte Kurzform einer Fehlermeldung (ohne Zahlen, Pfade, Hex-Werte),
    damit gleiche Fehler an verschiedenen Orten gleich aussehen."""
    zeilen = [z.strip() for z in text.splitlines() if z.strip()]
    if not zeilen:
        return ""
    kandidaten = [z for z in zeilen if FEHLERWOERTER.search(z)]
    s = " ".join((kandidaten or zeilen)[-3:]).lower()
    s = re.sub(r"0x[0-9a-f]+", " ", s)
    s = re.sub(r"(?:/[\w.@+~-]+)+", " <pfad> ", s)
    s = re.sub(r"\d+", " ", s)
    s = re.sub(r"[^a-zäöüß<>_ -]+", " ", s)
    return " ".join(s.split())[:300]


def clean_for_ai(text):
    """Entfernt Escape-Sequenzen und löst Wagenrücklauf-Überschreibungen (Fortschrittsbalken) auf."""
    text = ANSI.sub("", text).replace("\r\n", "\n")
    zeilen = []
    for z in text.split("\n"):
        teile = [t for t in z.split("\r") if t]
        zeilen.append(teile[-1] if teile else "")
    return CTRL.sub("", "\n".join(zeilen))


class Datenbank:
    """Lokale SQLite-Datenbank: ausgeführte Befehle, Fehler, KI-Analysen, Vorschläge und
    ob ein Vorschlag geholfen hat. Wird nur im GUI-Thread benutzt."""

    def __init__(self, pfad=DB_FILE):
        self.pfad = pfad
        self.con = None
        self.fehler = ""
        try:
            pfad.parent.mkdir(parents=True, exist_ok=True)
            self.con = sqlite3.connect(str(pfad))
            self.con.row_factory = sqlite3.Row
            self.con.execute("PRAGMA foreign_keys = ON")
            self.con.executescript(SCHEMA_SQL)
            self.con.execute("PRAGMA user_version = 1")
            self.con.commit()
            try:
                os.chmod(pfad, 0o600)
            except OSError:
                pass
        except (sqlite3.Error, OSError) as e:
            self.con = None
            self.fehler = str(e)

    def schliessen(self):
        if self.con is not None:
            try:
                self.con.close()
            except sqlite3.Error:
                pass
            self.con = None

    # ---------- Schreiben

    def befehl_speichern(self, befehl, verzeichnis, exit_code, ausgabe, modus, ausgabe_speichern=True):
        """Speichert einen ausgeführten Befehl. Ausgabe und Signatur nur bei Fehlern und nur wenn erlaubt;
        die Ausgabe wird vorher bereinigt (Passwörter, Tokens). Gibt die ID zurück."""
        if self.con is None:
            return None
        try:
            sig, auszug = "", ""
            if ausgabe_speichern and exit_code != 0:
                sig = fehler_signatur(ausgabe)
                auszug = redact(tail(ausgabe, AUSGABE_MAX))
            cur = self.con.execute(
                "INSERT INTO befehle (zeit, befehl, programm, verzeichnis, exit_code, ausgabe, signatur, modus) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), befehl, programm_von(befehl), verzeichnis,
                 exit_code, auszug, sig, modus))
            self.con.execute(
                "DELETE FROM befehle WHERE id <= (SELECT id FROM befehle ORDER BY id DESC LIMIT 1 OFFSET ?)",
                (MAX_EINTRAEGE,))
            self.con.commit()
            return cur.lastrowid
        except sqlite3.Error as e:
            self.fehler = str(e)
            return None

    def analyse_speichern(self, befehl_id, erklaerung, befehle):
        """Speichert Erklärung und Vorschläge der KI; gibt die Vorschlags-IDs zurück."""
        ids = []
        if self.con is None or not befehl_id:
            return ids
        try:
            self.con.execute("UPDATE befehle SET erklaerung = ? WHERE id = ?", (erklaerung, befehl_id))
            # frühere, noch nicht ausgeführte Vorschläge dieses Eintrags ersetzen (erneute Analyse)
            self.con.execute("DELETE FROM vorschlaege WHERE befehl_id = ? AND ausgefuehrt = 0", (befehl_id,))
            for nr, b in enumerate(befehle, 1):
                cur = self.con.execute(
                    "INSERT INTO vorschlaege (befehl_id, nr, befehl, beschreibung, riskant) VALUES (?, ?, ?, ?, ?)",
                    (befehl_id, nr, b["befehl"], b["beschreibung"], int(b["riskant"])))
                ids.append(cur.lastrowid)
            self.con.commit()
        except sqlite3.Error as e:
            self.fehler = str(e)
            return []
        return ids

    def vorschlag_ausgefuehrt(self, vorschlag_id, exit_code):
        """Merkt sich, ob ein ausgeführter Vorschlag erfolgreich (Exit-Code 0) war."""
        if self.con is None or vorschlag_id is None:
            return
        try:
            self.con.execute(
                "UPDATE vorschlaege SET ausgefuehrt = 1, exit_code = ?, erfolgreich = ? WHERE id = ?",
                (exit_code, 1 if exit_code == 0 else 0, vorschlag_id))
            self.con.commit()
        except sqlite3.Error as e:
            self.fehler = str(e)

    def eintrag_loeschen(self, befehl_id):
        if self.con is None:
            return
        try:
            self.con.execute("DELETE FROM befehle WHERE id = ?", (befehl_id,))
            self.con.commit()
        except sqlite3.Error as e:
            self.fehler = str(e)

    def alles_loeschen(self):
        if self.con is None:
            return
        try:
            self.con.execute("DELETE FROM befehle")
            self.con.commit()
            self.con.execute("VACUUM")
        except sqlite3.Error as e:
            self.fehler = str(e)

    # ---------- Lesen

    def befehle_fuer_vervollstaendigung(self, limit=300):
        if self.con is None:
            return []
        try:
            return [r[0] for r in self.con.execute(
                "SELECT befehl FROM befehle GROUP BY befehl ORDER BY MAX(id) DESC LIMIT ?", (limit,))]
        except sqlite3.Error:
            return []

    def anzahl(self):
        if self.con is None:
            return 0
        try:
            return self.con.execute("SELECT COUNT(*) FROM befehle").fetchone()[0]
        except sqlite3.Error:
            return 0

    def fix_bewaehrt(self, befehl):
        """Wie oft hat genau dieser Vorschlag schon (mit Exit-Code 0) geholfen?"""
        if self.con is None:
            return 0
        try:
            return self.con.execute(
                "SELECT COUNT(*) FROM vorschlaege WHERE befehl = ? AND erfolgreich = 1", (befehl,)).fetchone()[0]
        except sqlite3.Error:
            return 0

    def verlauf(self, suche="", limit=500):
        if self.con is None:
            return []
        try:
            return self.con.execute(
                """SELECT b.id, b.zeit, b.befehl, b.verzeichnis, b.exit_code, b.ausgabe, b.erklaerung, b.modus,
                          (SELECT v.befehl FROM vorschlaege v
                            WHERE v.befehl_id = b.id AND v.erfolgreich = 1 ORDER BY v.id LIMIT 1) AS fix
                   FROM befehle b
                   WHERE ? = '' OR instr(lower(b.befehl), lower(?)) > 0
                         OR instr(lower(b.ausgabe), lower(?)) > 0 OR instr(lower(b.erklaerung), lower(?)) > 0
                   ORDER BY b.id DESC LIMIT ?""",
                (suche, suche, suche, suche, limit)).fetchall()
        except sqlite3.Error:
            return []

    def chat_kontext(self, frage, programme, limit=4):
        """Befehle aus der eigenen Historie, die bei diesem Nutzer funktioniert haben und zur Chat-Frage passen
        (genannte Programme, Stichwörter in früheren Vorschlags-Beschreibungen). Gibt (Text, Anzahl) zurück."""
        if self.con is None:
            return "", 0
        zeilen, gesehen = [], set()

        def add(cmd, beschreibung=""):
            cmd = (cmd or "").strip()
            if not cmd or cmd in gesehen or len(zeilen) >= limit:
                return
            gesehen.add(cmd)
            zeilen.append(f"- {cmd[:160]}" + (f"   ({beschreibung.strip()[:100]})" if beschreibung.strip() else ""))

        try:
            for prog in programme:
                for r in self.con.execute(
                        "SELECT befehl, beschreibung FROM vorschlaege WHERE erfolgreich = 1 AND "
                        "(befehl = ? OR befehl LIKE ? OR befehl LIKE ?) ORDER BY id DESC LIMIT 3",
                        (prog, prog + " %", "% " + prog + " %")):
                    add(r["befehl"], r["beschreibung"])
                for r in self.con.execute(
                        "SELECT befehl FROM befehle WHERE exit_code = 0 AND programm = ? ORDER BY id DESC LIMIT 2",
                        (prog,)):
                    add(r["befehl"])
            woerter = [w for w in dict.fromkeys(re.findall(r"[A-Za-zÄÖÜäöüß]{5,}", frage.lower()))
                       if w not in CHAT_STOPP][:6]
            for w in woerter:
                for r in self.con.execute(
                        "SELECT befehl, beschreibung FROM vorschlaege WHERE erfolgreich = 1 AND "
                        "beschreibung LIKE ? ORDER BY id DESC LIMIT 2", (f"%{w}%",)):
                    add(r["befehl"], r["beschreibung"])
        except sqlite3.Error as e:
            self.fehler = str(e)
        if not zeilen:
            return "", 0
        return ("Erfahrungen aus der Historie dieses Nutzers (diese Befehle haben bei ihm funktioniert):\n"
                + "\n".join(zeilen)), len(zeilen)

    def chat_speichern(self, chat_id, titel, inhalt):
        """Legt einen Chat an oder aktualisiert ihn; gibt die Chat-ID zurück."""
        if self.con is None:
            return chat_id
        try:
            jetzt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur = self.con.execute("UPDATE chats SET zeit = ?, titel = ?, inhalt = ? WHERE id = ?",
                                   (jetzt, titel, inhalt, chat_id)) if chat_id else None
            if cur is None or cur.rowcount == 0:
                cur = self.con.execute("INSERT INTO chats (zeit, titel, inhalt) VALUES (?, ?, ?)",
                                       (jetzt, titel, inhalt))
                chat_id = cur.lastrowid
            self.con.execute("DELETE FROM chats WHERE id NOT IN "
                             "(SELECT id FROM chats ORDER BY zeit DESC, id DESC LIMIT ?)", (MAX_CHATS,))
            self.con.commit()
        except sqlite3.Error as e:
            self.fehler = str(e)
        return chat_id

    def chats_liste(self):
        if self.con is None:
            return []
        try:
            return [dict(r) for r in self.con.execute(
                "SELECT id, zeit, titel FROM chats ORDER BY zeit DESC, id DESC LIMIT ?", (MAX_CHATS,))]
        except sqlite3.Error:
            return []

    def chat_laden(self, chat_id):
        if self.con is None:
            return None
        try:
            r = self.con.execute("SELECT id, zeit, titel, inhalt FROM chats WHERE id = ?", (chat_id,)).fetchone()
        except sqlite3.Error:
            return None
        return dict(r) if r else None

    def chat_loeschen(self, chat_id=None):
        """Löscht einen Chat; ohne ID alle gespeicherten Chats."""
        if self.con is None:
            return
        try:
            if chat_id is None:
                self.con.execute("DELETE FROM chats")
            else:
                self.con.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            self.con.commit()
        except sqlite3.Error as e:
            self.fehler = str(e)

    def kontext_fuer_ki(self, befehl, fehlertext, ausschliessen_id=None):
        """Baut den Historien-Kontext für die KI: zuletzt ausgeführte Befehle sowie Vorschläge, die bei
        ähnlichen früheren Fehlern geholfen bzw. nicht geholfen haben. Gibt (Text, Anzahl Treffer) zurück."""
        if self.con is None:
            return "", 0
        ausser = ausschliessen_id or -1
        teile, treffer = [], 0
        try:
            zuletzt = self.con.execute(
                "SELECT befehl, exit_code FROM befehle WHERE id != ? ORDER BY id DESC LIMIT 5", (ausser,)).fetchall()
            if zuletzt:
                zeilen = [f"- {r['befehl'][:200]} (Exit-Code {'?' if r['exit_code'] is None else r['exit_code']})"
                          for r in zuletzt]
                teile.append("Zuletzt ausgeführte Befehle (neueste zuerst):\n" + "\n".join(zeilen))

            prog, sig = programm_von(befehl or ""), fehler_signatur(fehlertext or "")
            bedingungen, params = [], []
            if prog:
                bedingungen.append("b.programm = ?")
                params.append(prog)
            if sig:
                bedingungen.append("b.signatur = ?")
                params.append(sig)
            if bedingungen:
                rows = self.con.execute(
                    "SELECT b.befehl, b.programm, b.signatur, v.befehl AS fix, v.erfolgreich "
                    "FROM vorschlaege v JOIN befehle b ON b.id = v.befehl_id "
                    "WHERE v.ausgefuehrt = 1 AND b.id != ? AND (" + " OR ".join(bedingungen) + ") "
                    "ORDER BY v.id DESC LIMIT 300", [ausser] + params).fetchall()
                tokens = set(sig.split())
                beste = {}
                for r in rows:
                    if sig and r["signatur"] == sig:
                        score = 1.0
                    else:
                        t2 = set(r["signatur"].split())
                        score = len(tokens & t2) / len(tokens | t2) if tokens and t2 else 0.0
                    if prog and r["programm"] == prog:
                        score += 0.1
                    if score < 0.35:
                        continue
                    key = (r["fix"], bool(r["erfolgreich"]))
                    if key not in beste or score > beste[key][0]:
                        beste[key] = (score, r)
                geordnet = sorted(beste.items(), key=lambda kv: kv[1][0], reverse=True)
                geholfen = [(k[0], v[1]["befehl"]) for k, v in geordnet if k[1]][:3]
                nicht = [(k[0], v[1]["befehl"]) for k, v in geordnet if not k[1]][:3]
                treffer = len(geholfen) + len(nicht)
                if treffer:
                    zeilen = [f"- Hat geholfen: {fix}   (damals bei: {alt[:150]})" for fix, alt in geholfen]
                    zeilen += [f"- Hat NICHT geholfen: {fix}   (damals bei: {alt[:150]})" for fix, alt in nicht]
                    teile.append("Erfahrungen aus der lokalen Historie bei ähnlichen früheren Fehlern:\n"
                                 + "\n".join(zeilen))
        except sqlite3.Error as e:
            self.fehler = str(e)
        return "\n\n".join(teile), treffer


CHAT_STOPP = {"welche", "welcher", "welches", "wieviel", "damit", "dieser", "diese", "dieses", "dabei", "einen",
              "einem", "eines", "gibt", "machen", "mache", "finde", "finden", "kann", "kannst", "möchte",
              "moechte", "mein", "meine", "meinen", "unter", "linux", "befehl", "kommandozeile", "terminal",
              "zeige", "zeigen", "anzeigen", "wenn", "welchen", "dafür", "alle", "alles", "nach"}

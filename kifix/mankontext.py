"""Optionsübersicht aus man-Seiten als Kontext für die KI."""

import os
import re
import shutil
import subprocess

from .backends import waehle_backend

# Wörter, die zugleich ein Programmname sind, hier aber fast immer normale Sprache (deutsche Fragen)
MAN_STOPP = {"man", "du", "dir", "w", "who", "last", "at", "as", "id", "test", "time", "link", "yes", "true",
             "false", "wait", "read", "join", "split", "will", "so", "wo", "was", "wie", "ein", "die", "der",
             "das", "mit", "von", "und", "oder", "ich", "es", "er", "sie", "wir", "ihr", "mal", "bei", "ab"}


DE_EN = {
    "größe": "size", "groesse": "size", "größer": "size", "groesser": "size", "kleiner": "size", "grösser": "size",
    "datei": "file", "dateien": "file", "ordner": "directory", "verzeichnis": "directory",
    "verzeichnisse": "directory", "löschen": "delete", "loeschen": "delete", "entfernen": "remove",
    "suchen": "search", "suche": "search", "finden": "find", "finde": "find", "zeit": "time", "älter": "older",
    "alter": "time", "geändert": "modified", "kopieren": "copy", "verschieben": "move", "umbenennen": "rename",
    "rechte": "permission", "berechtigung": "permission", "besitzer": "owner", "ausschließen": "exclude",
    "ausschliessen": "exclude", "rekursiv": "recursive", "sortieren": "sort", "zählen": "count",
    "anzeigen": "list", "liste": "list", "ausführlich": "verbose", "testlauf": "dry-run", "simulieren": "dry-run",
    "komprimieren": "compress", "archiv": "archive", "passwort": "password", "netzwerk": "network",
    "prozess": "process", "beenden": "kill", "speicher": "memory", "festplatte": "disk", "platz": "space",
    "benutzer": "user", "gruppe": "group", "versteckt": "hidden", "leer": "empty", "verknüpfung": "link",
    "ersetzen": "replace", "zeile": "line", "muster": "pattern", "ignorieren": "ignore", "zusammenfassung": "summary",
    "lesbar": "human-readable", "sicherung": "backup", "fortschritt": "progress", "übertragen": "transfer",
    "dateisystem": "filesystem file-system", "überschreiben": "overwrite", "rückfrage": "interactive prompt",
    "bestätigen": "interactive prompt", "symbolisch": "symbolic", "tiefe": "depth", "maximal": "max",
    "nur": "only", "leise": "quiet", "still": "quiet", "stumm": "quiet", "farbe": "color", "farbig": "color",
    "zeitstempel": "timestamp", "eigentümer": "owner", "tauschen": "swap", "wiederholen": "retry",
    "ausgabe": "output", "eingabe": "input", "pfad": "path", "namen": "name", "name": "name",
}


def _stichworte(text):
    woerter = {w for w in re.findall(r"[A-Za-zÄÖÜäöüß-]{3,}", (text or "").lower())}
    return woerter | {x for w in woerter if w in DE_EN for x in DE_EN[w].split()}


def befehle_in_text(text, limit=2):
    """Programmnamen, die in einer Frage vorkommen (in `Backticks` bevorzugt); nur installierte Programme."""
    gefunden = []
    for t in re.findall(r"`([A-Za-z][\w.+-]{1,30})`", text or ""):
        if shutil.which(t) and t not in gefunden:
            gefunden.append(t)
    for t in re.findall(r"[A-Za-z][A-Za-z0-9.+_-]{1,30}", text or ""):
        if t in gefunden or t.lower() in MAN_STOPP or not t.islower() and not t.isalnum():
            continue
        if shutil.which(t):
            gefunden.append(t)
    return gefunden[:limit]


_man_cache = {}


def man_optionen(programm):
    """Liest die man-Seite und liefert {"synopsis": str, "optionen": [str, …]} (kompakt); None, wenn es keine gibt."""
    if programm in _man_cache:
        return _man_cache[programm]
    ergebnis = None
    man = shutil.which("man")
    if man and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", programm or ""):
        try:
            res = subprocess.run(
                [man, "-P", "cat", programm], capture_output=True, text=True, timeout=4,
                stdin=subprocess.DEVNULL,
                env={**os.environ, "LC_ALL": "C", "MANWIDTH": "100", "MANPAGER": "cat", "PAGER": "cat"})
            text = re.sub(r".\x08", "", res.stdout) if res.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            text = ""
        if text.strip() and "minimized" not in text[:200]:
            ergebnis = _man_parsen(text)
    _man_cache[programm] = ergebnis
    return ergebnis


def _man_parsen(text):
    zeilen = text.splitlines()
    sektion, synopsis, optionen, i = "", [], [], 0
    while i < len(zeilen):
        z = zeilen[i]
        if z and not z[0].isspace() and re.fullmatch(r"[A-Z][A-Z0-9 /&-]+", z.strip()):
            sektion = z.strip()
            i += 1
            continue
        if sektion == "SYNOPSIS" and z.strip():
            synopsis.append(" ".join(z.split()))
        m = re.match(r"^( {3,10})(-{1,2}[A-Za-z0-9?@][^\n]*)$", z)
        if m:
            einzug, kopf = len(m.group(1)), m.group(2).rstrip()
            beschr = ""
            if re.search(r"\s{2,}\S", kopf):                       # Beschreibung steht in derselben Zeile
                kopf, beschr = re.split(r"\s{2,}", kopf, maxsplit=1)
            j = i + 1
            while j < len(zeilen) and len(beschr) < 140:
                nz = zeilen[j]
                if not nz.strip():
                    if beschr:
                        break
                    j += 1
                    continue
                if len(nz) - len(nz.lstrip()) <= einzug:
                    break
                beschr += (" " if beschr else "") + nz.strip()
                j += 1
            eintrag = " ".join(kopf.split()) + (f"  – {' '.join(beschr.split())[:140]}" if beschr else "")
            optionen.append(eintrag)
            i = j
            continue
        i += 1
    if not optionen:
        return None
    return {"synopsis": " ".join(synopsis)[:500], "optionen": optionen[:500]}


def man_kontext(programme, extra, budget):
    """Kompakte Referenz aus den man-Seiten. Bei langen Optionslisten werden die zur Frage/zum Befehl
    passenden Optionen bevorzugt. Gibt (Text, [Programme mit Treffer]) zurück."""
    stichworte = _stichworte(extra)
    flags = set(re.findall(r"(?<![\w-])--?[A-Za-z][\w-]*", extra or ""))
    teile, namen = [], []
    je = max(800, budget // max(1, len(programme)))
    for prog in programme:
        info = man_optionen(prog)
        if not info:
            continue
        optionen = info["optionen"]

        def punkte(o):
            kopf = o.split("  – ")[0]
            tokens = set(re.findall(r"--?[A-Za-z0-9][\w-]*", kopf))
            return sum(1 for k in stichworte if k in o.lower()) + 3 * len(flags & tokens)

        rang = sorted(range(len(optionen)), key=lambda k: (-punkte(optionen[k]), k))
        genutzt, auswahl = len(info["synopsis"]) + 80, []
        for k in rang:
            if genutzt + len(optionen[k]) + 3 > je:
                break
            auswahl.append(k)
            genutzt += len(optionen[k]) + 3
        auswahl.sort()
        kopf = f"man-Referenz zu »{prog}« (Auszug, {len(auswahl)} von {len(optionen)} Optionen):"
        if info["synopsis"]:
            kopf += f"\nSynopsis: {info['synopsis']}"
        teile.append(kopf + "\nOptionen:\n" + "\n".join(f"  {optionen[k]}" for k in auswahl))
        namen.append(prog)
    return "\n\n".join(teile), namen


def programm_info(prog):
    """Wo liegt das Programm und (unter Arch) aus welchem Paket stammt es? Führt das Programm NICHT aus."""
    if not prog:
        return ""
    pfad = shutil.which(prog)
    if not pfad:
        return f"Programm »{prog}«: nicht gefunden (nicht installiert oder nicht im PATH)"
    info = f"Programm »{prog}«: {pfad}"
    if shutil.which("pacman"):
        try:
            paket = subprocess.run(["pacman", "-Qoq", pfad], capture_output=True, text=True, timeout=3,
                                   stdin=subprocess.DEVNULL).stdout.strip()
            if paket:
                ver = subprocess.run(["pacman", "-Q", paket], capture_output=True, text=True, timeout=3,
                                     stdin=subprocess.DEVNULL).stdout.strip()
                info += f" (Paket {ver or paket})"
        except (OSError, subprocess.SubprocessError):
            pass
    return info


def man_budget(cfg):
    """Zeichenbudget für die man-Referenz: lokal knapp (CPU), online großzügiger."""
    try:
        backend, __ = waehle_backend(cfg)
    except RuntimeError:
        backend = "ollama"
    return 2200 if backend == "ollama" else 4500

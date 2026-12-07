"""Paketbefehle einer anderen Distributionsfamilie erkennen, übersetzen und KI-Vorschläge bereinigen.

Beispiel: »sudo apt update« unter Manjaro scheitert mit »Befehl nicht gefunden«. Die richtige Antwort steht
fest (»sudo pacman -Syu«), dafür braucht es keine KI – die würde (v. a. ein kleines lokales Modell) nur raten.
Alles hier arbeitet mit übergebenen Werten (``familie``, ``which``) und ist ohne das echte System testbar.
"""

import re
import shlex
import shutil

from .i18n import _
from .konfig import RISKANT
from .systemprofil import FAMILIEN

# Programm → Familie, zu der es gehört
PM_FAMILIE = {
    "apt": "debian", "apt-get": "debian", "aptitude": "debian",
    "dnf": "rhel", "yum": "rhel", "zypper": "suse", "pacman": "arch",
}

# Befehl der Zielfamilie je Aktion (Familien ohne Eintrag werden nicht übersetzt)
ZIEL = {
    "index": {"arch": "sudo pacman -Syu", "debian": "sudo apt update",
              "rhel": "sudo dnf makecache", "suse": "sudo zypper refresh"},
    "upgrade": {"arch": "sudo pacman -Syu", "debian": "sudo apt upgrade",
                "rhel": "sudo dnf upgrade", "suse": "sudo zypper update"},
    "install": {"arch": "sudo pacman -S", "debian": "sudo apt install",
                "rhel": "sudo dnf install", "suse": "sudo zypper install"},
    "remove": {"arch": "sudo pacman -Rns", "debian": "sudo apt remove",
               "rhel": "sudo dnf remove", "suse": "sudo zypper remove"},
    "search": {"arch": "pacman -Ss", "debian": "apt search", "rhel": "dnf search", "suse": "zypper search"},
    "info": {"arch": "pacman -Si", "debian": "apt show", "rhel": "dnf info", "suse": "zypper info"},
}
MIT_PAKETEN = {"install", "remove", "search", "info"}
BESCHREIBUNG = {
    "index": "Paketquellen abgleichen",
    "upgrade": "Alle installierten Pakete aktualisieren",
    "install": "Pakete installieren",
    "remove": "Pakete entfernen",
    "search": "Pakete suchen",
    "info": "Paketinformationen anzeigen",
}
# Zusatzhinweise je (Zielfamilie, Aktion)
ZUSATZ = {
    ("arch", "index"): "Arch/Manjaro gleichen die Paketquellen nur zusammen mit einem Update ab (ein einzelnes "
                       "»-Sy« führt zu nicht unterstützten Teil-Updates)",
}

APT_AKTIONEN = {"update": "index", "upgrade": "upgrade", "full-upgrade": "upgrade", "dist-upgrade": "upgrade",
                "install": "install", "remove": "remove", "purge": "remove", "search": "search", "show": "info"}
DNF_AKTIONEN = {"makecache": "index", "check-update": "index", "upgrade": "upgrade", "update": "upgrade",
                "install": "install", "remove": "remove", "erase": "remove", "search": "search", "info": "info"}
ZYPPER_AKTIONEN = {"refresh": "index", "ref": "index", "update": "upgrade", "up": "upgrade", "dup": "upgrade",
                   "dist-upgrade": "upgrade", "install": "install", "in": "install", "remove": "remove",
                   "rm": "remove", "search": "search", "se": "search", "info": "info", "if": "info"}
QUELL_AKTIONEN = {"apt": APT_AKTIONEN, "apt-get": APT_AKTIONEN, "aptitude": APT_AKTIONEN,
                  "dnf": DNF_AKTIONEN, "yum": DNF_AKTIONEN, "zypper": ZYPPER_AKTIONEN}

SUDO_MIT_ARGUMENT = {"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U", "-T"}
VERKETTUNG = re.compile(r"&&|\|\||[;|`\n]|\$\(")
BINDESTRICHE = re.compile(r"(?<!\S)[\u2010-\u2015\u2212]+(?=[A-Za-z])")


def _woerter(cmd):
    try:
        return shlex.split(cmd)
    except ValueError:
        return cmd.split()


def _programm_und_argumente(cmd):
    """(Programmname, Argumente) eines einfachen Befehls; sudo/doas und VAR=wert-Vorsätze werden übersprungen.
    (None, []) bei verketteten oder leeren Befehlen."""
    if not cmd or VERKETTUNG.search(cmd):
        return None, []
    w = _woerter(cmd.strip())
    i = 0
    while i < len(w):
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w[i]):
            i += 1
        elif w[i] in ("sudo", "doas", "pkexec", "env"):
            i += 1
            while i < len(w) and w[i].startswith("-"):
                i += 2 if w[i] in SUDO_MIT_ARGUMENT else 1
        else:
            break
    if i >= len(w):
        return None, []
    return w[i].rsplit("/", 1)[-1], w[i + 1:]


def fremder_paketmanager(cmd, familie, which=shutil.which):
    """Programmname, wenn der Befehl einen Paketmanager einer ANDEREN Familie aufruft, der hier nicht installiert
    ist (z. B. »apt« unter Arch); sonst None."""
    prog, __ = _programm_und_argumente(cmd)
    if familie and prog in PM_FAMILIE and PM_FAMILIE[prog] != familie and not which(prog):
        return prog
    return None


def _aktion_und_pakete(prog, args):
    """(Aktion, [Pakete]) oder (None, [])."""
    if prog == "pacman":
        flags = "".join(a.lstrip("-") for a in args if a.startswith("-") and not a.startswith("--"))
        pakete = [a for a in args if not a.startswith("-")]
        if "R" in flags:
            return "remove", pakete
        if "S" in flags:
            if "u" in flags:
                return "upgrade", []
            if "s" in flags:
                return "search", pakete
            if "i" in flags:
                return "info", pakete
            return ("install", pakete) if pakete else ("index", [])
        return None, []
    tabelle = QUELL_AKTIONEN.get(prog)
    sub = next((a for a in args if not a.startswith("-")), None)
    if not tabelle or sub not in tabelle:
        return None, []
    pakete = [a for a in args[args.index(sub) + 1:] if not a.startswith("-")]
    aktion = tabelle[sub]
    return aktion, pakete if aktion in MIT_PAKETEN else []


def direktantwort(cmd, profil, which=shutil.which):
    """Fertige Analyse (Erklärung, [Befehl-Dict]) für einen Paketbefehl der falschen Distribution – oder None,
    wenn nicht eindeutig übersetzbar (dann fragt kifix die KI)."""
    familie = profil.get("familie")
    prog = fremder_paketmanager(cmd, familie, which)
    if not prog or familie not in ZIEL["index"]:
        return None
    __, args = _programm_und_argumente(cmd)
    aktion, pakete = _aktion_und_pakete(prog, args)
    if not aktion:
        return None
    neu = ZIEL[aktion][familie] + "".join(" " + shlex.quote(p) for p in pakete)
    pm = FAMILIEN[familie][1]
    quelle = FAMILIEN[PM_FAMILIE[prog]][0]
    beschreibung = _(BESCHREIBUNG[aktion]) + _(" mit {pm}", pm=pm)
    if (familie, aktion) in ZUSATZ:
        beschreibung += " – " + _(ZUSATZ[(familie, aktion)])
    elif aktion == "install":
        beschreibung += _(" (Paketnamen können abweichen; mit »{befehl} <Name>« prüfen)", befehl=ZIEL['search'][familie])
    erklaerung = _("»{prog}« ist der Paketmanager der {quelle} und auf diesem System ({system}) nicht vorhanden. "
                   "Hier heißt das passende Werkzeug {pm}.",
                   prog=prog, quelle=_(quelle), system=profil.get('name') or 'Linux', pm=pm)
    return erklaerung, [{"befehl": neu, "beschreibung": beschreibung, "riskant": bool(RISKANT.search(neu))}]


def hinweis_fuer_ki(cmd, profil, which=shutil.which):
    """Zeile für die KI-Nachricht, wenn ein fremder Paketmanager benutzt wurde (sonst leer)."""
    prog = fremder_paketmanager(cmd, profil.get("familie"), which)
    if not prog:
        return ""
    return (f"Hinweis (automatisch erkannt): »{prog}« gehört zur {FAMILIEN[PM_FAMILIE[prog]][0]}. "
            f"Dieses System nutzt {FAMILIEN[profil['familie']][1]}; Fremde Paketmanager nicht vorschlagen.")


# Wörter in einer Nutzerfrage, die auf eine bestimmte Distributionsfamilie hinweisen
FRAGE_WOERTER = {
    "suse": r"suse|opensuse|zypper|tumbleweed|sles",
    "debian": r"debian|ubuntu|linux\s?mint|mint|kali|apt|apt-get|aptitude",
    "rhel": r"fedora|rhel|red\s?hat|centos|rocky|alma(?:linux)?|dnf|yum",
    "arch": r"arch(?:\s?linux)?|manjaro|endeavour(?:os)?|pacman",
    "alpine": r"alpine|apk",
    "gentoo": r"gentoo|emerge|portage",
    "nixos": r"nixos",
    "void": r"void\s?linux|xbps",
}
_FRAGE_RE = {k: re.compile(r"(?<![\w-])(?:" + v + r")(?![\w-])", re.IGNORECASE) for k, v in FRAGE_WOERTER.items()}
WICHTIG_RE = re.compile(r"; WICHTIG: [^\n]*?(?=; Benutzer:)")


def frage_fremde_familie(frage, familie):
    """Familie einer ANDEREN Distribution, nach der die Frage ausdrücklich fragt (z. B. »auf suse«), sonst None.

    Dann gilt die Regel »nur Befehle für dieses System« nicht: der Nutzer will die Antwort für das andere System.
    """
    if not frage or not familie:
        return None
    for key, muster in _FRAGE_RE.items():
        if key != familie and muster.search(frage):
            return key
    return None


def fremdfrage_hinweis(key):
    """Anweisung an die KI, die Frage für die genannte andere Distribution zu beantworten."""
    name, pm = FAMILIEN[key]
    return (f"Hinweis (automatisch erkannt): Die Frage des Nutzers betrifft {name} ({pm}), nicht dieses System. "
            f"Beantworte genau diese Frage für {name}: nenne den passenden Befehl bzw. das Vorgehen dort und gib ihn "
            f"in \"befehle\" an. Die Einschränkung auf die Paketverwaltung dieses Systems gilt hier ausdrücklich "
            f"nicht. Weise kurz darauf hin, dass der Befehl auf diesem System nicht funktioniert.")


def normalisiere_befehl(cmd):
    """Ersetzt typografische Striche und Anführungszeichen (häufiger KI-Fehler: »–Syu« statt »-Syu«)."""
    cmd = BINDESTRICHE.sub(lambda m: "--" if len(m.group()) > 1 else "-", cmd)
    return (cmd.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")).strip()


def bereinige_befehle(befehle, familie, which=shutil.which, maximal=3):
    """Säubert die Vorschläge der KI: typografische Zeichen ersetzen, Befehle mit fremdem Paketmanager und
    Doppelte entfernen, ``riskant`` aus dem Muster mitrechnen."""
    ergebnis, gesehen = [], set()
    for b in befehle:
        cmd = normalisiere_befehl(b["befehl"])
        if not cmd or cmd in gesehen or fremder_paketmanager(cmd, familie, which):
            continue
        gesehen.add(cmd)
        ergebnis.append(dict(b, befehl=cmd, riskant=bool(b.get("riskant")) or bool(RISKANT.search(cmd))))
    return ergebnis[:maximal]

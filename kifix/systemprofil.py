"""Erkennt Distribution, Paketmanager, Desktop und fehlende Entwicklungswerkzeuge – als Kontext für die KI.

Alles Reine (os-release lesen, Familie bestimmen, Desktop erkennen, Text bauen) arbeitet mit übergebenen
Werten und lässt sich ohne das echte System testen; nur ``system_profil()`` fragt das laufende System ab.
"""

import os
import platform
import shutil
import subprocess
import threading
from pathlib import Path

# Distributionsfamilie → (Anzeigename, nativer Paketmanager, Befehle, die dort NICHT passen)
FAMILIEN = {
    "arch": ("Arch-Familie", "pacman"),
    "debian": ("Debian-Familie", "apt"),
    "rhel": ("Fedora/RHEL-Familie", "dnf"),
    "suse": ("openSUSE-Familie", "zypper"),
    "alpine": ("Alpine", "apk"),
    "void": ("Void", "xbps-install"),
    "gentoo": ("Gentoo", "emerge"),
    "nixos": ("NixOS", "nix"),
}
# Zuordnung der ID bzw. ID_LIKE aus /etc/os-release zur Familie
ID_ZU_FAMILIE = {
    "arch": "arch", "manjaro": "arch", "endeavouros": "arch", "garuda": "arch", "cachyos": "arch", "artix": "arch",
    "debian": "debian", "ubuntu": "debian", "linuxmint": "debian", "pop": "debian", "raspbian": "debian",
    "kali": "debian", "elementary": "debian", "zorin": "debian",
    "fedora": "rhel", "rhel": "rhel", "centos": "rhel", "rocky": "rhel", "almalinux": "rhel", "ol": "rhel",
    "suse": "suse", "opensuse": "suse", "opensuse-tumbleweed": "suse", "opensuse-leap": "suse", "sles": "suse",
    "alpine": "alpine", "void": "void", "gentoo": "gentoo", "nixos": "nixos",
}
# Alle Programme, nach denen gesucht wird, in der Reihenfolge der Anzeige
PAKETMANAGER = (
    ("pacman", "nativ"), ("yay", "AUR-Helfer"), ("paru", "AUR-Helfer"),
    ("apt", "nativ"), ("dnf", "nativ"), ("zypper", "nativ"), ("apk", "nativ"), ("xbps-install", "nativ"),
    ("emerge", "nativ"), ("nix", "zusätzlich"), ("flatpak", "zusätzlich"), ("snap", "zusätzlich"),
)
# Werkzeuge, deren Fehlen bei Build- und Installationsfehlern oft die Ursache ist
GRUNDWERKZEUGE = ("git", "curl", "wget", "gcc", "make", "sudo")

DESKTOP_NAMEN = {
    "kde": "KDE Plasma", "gnome": "GNOME", "xfce": "Xfce", "lxqt": "LXQt", "lxde": "LXDE", "mate": "MATE",
    "cinnamon": "Cinnamon", "x-cinnamon": "Cinnamon", "budgie": "Budgie", "deepin": "Deepin", "pantheon": "Pantheon",
    "cosmic": "COSMIC", "sway": "Sway", "hyprland": "Hyprland", "i3": "i3", "unity": "Unity", "enlightenment": "Enlightenment",
}


def lese_os_release(text):
    """Schlüssel/Wert-Paare aus dem Text einer os-release-Datei."""
    werte = {}
    for zeile in text.splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#") or "=" not in zeile:
            continue
        schluessel, wert = zeile.split("=", 1)
        werte[schluessel.strip()] = wert.strip().strip('"').strip("'")
    return werte


def familie_von(osr):
    """Familien-Schlüssel (»arch«, »debian«, …) aus ID und ID_LIKE; None, wenn unbekannt."""
    kandidaten = [osr.get("ID", "").lower()] + osr.get("ID_LIKE", "").lower().split()
    for k in kandidaten:
        if k in ID_ZU_FAMILIE:
            return ID_ZU_FAMILIE[k]
    return None


def desktop_erkennen(env):
    """(Desktop-Name oder '', Sitzungstyp oder '') aus den Umgebungsvariablen."""
    roh = env.get("XDG_CURRENT_DESKTOP") or env.get("DESKTOP_SESSION") or ""
    name = ""
    for teil in roh.replace(";", ":").split(":"):
        teil = teil.strip()
        if teil and teil.lower() not in ("ubuntu", "unity7"):
            name = DESKTOP_NAMEN.get(teil.lower(), teil)
            break
    if not name and roh:
        name = DESKTOP_NAMEN.get(roh.split(":")[0].lower(), roh.split(":")[0])
    sitzung = (env.get("XDG_SESSION_TYPE") or "").lower()
    return name, sitzung if sitzung in ("wayland", "x11") else ""


def _ausfuehren(args, timeout=4):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


# Kernpakete der RPM-Entwicklungsgruppen: Ist die Gruppe nicht als Ganzes installiert, aber alle diese
# Pakete sind da (einzeln nachinstalliert), gilt die Umgebung trotzdem als vollständig.
RPM_KERNPAKETE = ("gcc", "gcc-c++", "make", "automake", "autoconf", "libtool", "patch", "binutils")


def _installierte_rpms(run):
    """Menge der installierten RPM-Paketnamen; None, wenn rpm nicht abgefragt werden konnte."""
    ausgabe = run(["rpm", "-qa", "--qf", "%{NAME}\\n"])
    return {z.strip() for z in ausgabe.splitlines() if z.strip()} if ausgabe else None


def _rpm_gruppe(name, installiert, run):
    """Gemeinsame Logik für Fedora und openSUSE: Gruppe/Muster installiert → None; sonst fehlende Kernpakete."""
    if installiert:
        return None
    vorhanden = _installierte_rpms(run)
    if vorhanden is None:
        return (name, [])
    fehlt = [p for p in RPM_KERNPAKETE if p not in vorhanden]
    return (name, fehlt) if fehlt else None


def _dnf_gruppe_installiert(run):
    """True/False, ob »Development Tools« installiert ist; None, wenn dnf nicht befragt werden konnte.
    Erkennt die Ausgabe von dnf4 (Zeile »Development Tools«) und dnf5 (Tabelle mit der ID »development-tools«)."""
    ausgabe = run(["dnf", "group", "list", "--installed"])
    if ausgabe is None:
        return None
    return any(z.strip() == "Development Tools" or "development-tools" in z.split() for z in ausgabe.splitlines())


def _zypper_muster_installiert(run):
    """True/False, ob das Muster »devel_basis« installiert ist (Status »i« oder »i+«); None bei Fehler."""
    ausgabe = run(["zypper", "--non-interactive", "search", "--installed-only", "-t", "pattern", "devel_basis"])
    if ausgabe is None:
        return None
    for zeile in ausgabe.splitlines():
        spalten = [t.strip() for t in zeile.split("|")]
        if len(spalten) >= 2 and spalten[1] == "devel_basis" and spalten[0].startswith("i"):
            return True
    return False


def fehlende_gruppe(familie, run=_ausfuehren):
    """Prüft das Entwicklungs-Metapaket der Familie (Arch: base-devel, Debian: build-essential, Fedora:
    »Development Tools«, openSUSE: devel_basis). Gibt (Name, [fehlende Teile]) zurück oder None, wenn es
    vollständig ist oder nicht geprüft werden konnte. Eine leere Liste heißt: fehlt, Einzelteile unbekannt."""
    if familie == "arch":
        alle = run(["pacman", "-Sg", "base-devel"])
        if not alle:
            return None
        soll = {z.split()[-1] for z in alle.splitlines() if z.strip()}
        ist = {z.split()[-1] for z in (run(["pacman", "-Qg", "base-devel"]) or "").splitlines() if z.strip()}
        fehlt = sorted(soll - ist)
        return ("base-devel", fehlt) if fehlt else None
    if familie == "debian":
        status = run(["dpkg-query", "-W", "-f=${Status}", "build-essential"])
        if status is None or "install ok installed" not in status:
            return ("build-essential", [])
    if familie == "rhel":
        return _rpm_gruppe("Development Tools", _dnf_gruppe_installiert(run), run)
    if familie == "suse":
        return _rpm_gruppe("devel_basis", _zypper_muster_installiert(run), run)
    return None


def profil_erstellen(os_text, env, which=shutil.which, run=_ausfuehren, kernel="", shell="",
                     systemd_pfad=Path("/run/systemd/system")):
    """Baut das Profil aus Rohdaten (testbar). Gibt ein Dictionary zurück."""
    osr = lese_os_release(os_text)
    familie = familie_von(osr)
    desktop, sitzung = desktop_erkennen(env)
    pms = [(name, rolle) for name, rolle in PAKETMANAGER if which(name)]
    fehlende = [w for w in GRUNDWERKZEUGE if not which(w)]
    gruppe = fehlende_gruppe(familie, run) if familie else None
    return {
        "name": osr.get("PRETTY_NAME") or osr.get("NAME") or "Linux",
        "id": osr.get("ID", ""),
        "version": osr.get("VERSION_ID", ""),
        "familie": familie,
        "kernel": kernel,
        "shell": shell,
        "desktop": desktop,
        "sitzung": sitzung,
        "paketmanager": pms,
        "systemd": systemd_pfad.exists(),
        "fehlende_werkzeuge": fehlende,
        "fehlende_gruppe": gruppe,
    }


def profil_text(p):
    """Kompakter Text für die KI, inklusive der Regel, nur passende Befehle vorzuschlagen."""
    familie = FAMILIEN.get(p["familie"])
    teile = [f"Distribution: {p['name']}" + (f" (Familie: {familie[0]})" if familie else "")]
    if p["kernel"]:
        teile.append(f"Kernel: {p['kernel']}")
    if p["shell"]:
        teile.append(f"Shell: {p['shell']}")
    if p["desktop"]:
        teile.append(f"Desktop: {p['desktop']}" + (f" ({p['sitzung']})" if p["sitzung"] else ""))
    else:
        teile.append("Desktop: keiner erkannt (evtl. reine Konsole)")
    if p["paketmanager"]:
        teile.append("Paketmanager: " + ", ".join(f"{n} ({r})" for n, r in p["paketmanager"]))
    else:
        teile.append("Paketmanager: unbekannt")
    teile.append("Init: systemd" if p["systemd"] else "Init: nicht systemd")
    fehlt = list(p["fehlende_werkzeuge"])
    if p["fehlende_gruppe"]:
        name, teilfehlt = p["fehlende_gruppe"]
        fehlt.insert(0, f"{name} (unvollständig: {', '.join(teilfehlt)})" if teilfehlt else name)
    if fehlt:
        teile.append("Nicht installiert: " + ", ".join(fehlt))
    if familie:
        fremd = sorted({pm for key, (__, pm) in FAMILIEN.items() if key != p["familie"]})
        teile.append(f"WICHTIG: Schlage nur Befehle vor, die auf dieser Distribution funktionieren "
                     f"(Paketverwaltung mit {familie[1]}, nicht mit {'/'.join(fremd)})")
    return "; ".join(teile)


_cache = None
_sperre = threading.Lock()


def system_profil(neu=False):
    """Profil des laufenden Systems; wird einmal ermittelt und dann gemerkt."""
    global _cache
    with _sperre:
        if _cache is None or neu:
            try:
                os_text = Path("/etc/os-release").read_text(encoding="utf-8", errors="replace")
            except OSError:
                os_text = ""
            _cache = profil_erstellen(os_text, os.environ, kernel=platform.release(),
                                      shell=os.path.basename(os.environ.get("SHELL", "")))
        return _cache


def system_profil_text(neu=False):
    return profil_text(system_profil(neu))

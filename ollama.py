"""Lokale KI: Ollama installieren, aktualisieren, starten und Modell laden."""

import json
import os
import platform
import re
import shutil
import signal
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .i18n import _
from .konfig import DATA_DIR, VERSION
from .netz import http_post_json

OLLAMA_DIR = DATA_DIR / "ollama"


OLLAMA_ARCH = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}


OLLAMA_DOWNLOAD = "https://ollama.com/download/ollama-linux-{arch}.{ext}"


OLLAMA_INSTALL_URL = "https://ollama.com/install.sh"


OLLAMA_INSTALL_CMD = f"curl -fsSL {OLLAMA_INSTALL_URL} | sh"  # offizielles Installationsskript


# Mindestversion für aktuelle Modelle (qwen3.8:27b und andere neue Manifeste benötigen 0.40+).
# Nur ein Hinweis im Protokoll – aktualisiert wird ausschließlich auf Wunsch (»Ollama-Update prüfen«).
MINDEST_OLLAMA_VERSION = (0, 40, 0)


def mb(n):
    return f"{n / 1_048_576:.0f} MB" if n < (1 << 30) else f"{n / (1 << 30):.1f} GB"


def ollama_version_text(version):
    return ".".join(map(str, version)) if version else "unbekannt"




def ollama_modellname(name):
    return name if ":" in name else name + ":latest"


def ollama_binary():
    pfad = shutil.which("ollama")
    if pfad:
        return pfad
    lokal = OLLAMA_DIR / "bin" / "ollama"
    return str(lokal) if lokal.exists() else None


def ollama_modelle(url, timeout=3):
    """Namen der installierten Modelle – None, wenn der Server nicht antwortet."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/tags", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return [m.get("name", "") for m in data.get("models", [])]


# Auswahl gängiger Ollama-Modelle: (Name, ungefähre Downloadgröße in GB, Kurzbeschreibung).
# Die Größen sind Richtwerte der Ollama-Bibliothek (Standard-Quantisierung); der Katalog ist fest eingebaut,
# die Prüfung braucht also keine Internetverbindung.
MODELL_KATALOG = (
    ("qwen2.5-coder:1.5b", 1.0, "sehr klein, für schwache Rechner"),
    ("qwen2.5-coder:3b", 1.9, "klein, für Befehle und Fehlermeldungen"),
    ("qwen2.5-coder:7b", 4.7, "ausgewogen, Standard von kifix"),
    ("qwen2.5-coder:14b", 9.0, "genauer, braucht viel Speicher"),
    ("qwen2.5-coder:32b", 20.0, "sehr genau, nur für starke Rechner"),
    ("llama3.2:3b", 2.0, "klein, allgemeine Fragen"),
    ("llama3.1:8b", 4.9, "allgemein, gute Sprachkenntnisse"),
    ("gemma3:4b", 3.3, "klein, mehrsprachig"),
    ("gemma3:12b", 8.1, "mehrsprachig, genauer"),
    ("mistral:7b", 4.1, "allgemein, schnell"),
    ("deepseek-r1:8b", 5.2, "denkt Schritt für Schritt, langsamer"),
)


def _meminfo_gb(feld):
    try:
        for zeile in Path("/proc/meminfo").read_text().splitlines():
            if zeile.startswith(feld + ":"):
                return int(zeile.split()[1]) / (1 << 20)
    except (OSError, ValueError, IndexError):
        pass
    return None


def _vram_gb():
    """Größter Grafikspeicher (NVIDIA über nvidia-smi, AMD über sysfs) in GB; None, wenn keiner gefunden wird."""
    werte = []
    if shutil.which("nvidia-smi"):
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                werte += [int(z.strip()) / 1024 for z in r.stdout.splitlines() if z.strip().isdigit()]
        except (OSError, subprocess.SubprocessError):
            pass
    for datei in Path("/sys/class/drm").glob("card[0-9]*/device/mem_info_vram_total"):
        try:
            werte.append(int(datei.read_text().strip()) / (1 << 30))
        except (OSError, ValueError):
            pass
    return max(werte) if werte else None


def _modell_ordner():
    """Ordner, in dem Ollama die Modelle ablegt (für die Prüfung des freien Platzes)."""
    kandidaten = [os.environ.get("OLLAMA_MODELS"), "/usr/share/ollama/.ollama/models",
                  str(Path.home() / ".ollama" / "models")]
    for k in kandidaten:
        if k and Path(k).exists():
            return Path(k)
    return Path.home()


def hardware_info():
    """Was dieser Rechner für Modelle bietet: {'ram', 'ram_frei', 'vram', 'platz'} (GB, None = unbekannt)."""
    try:
        platz = shutil.disk_usage(_modell_ordner()).free / (1 << 30)
    except OSError:
        platz = None
    return {"ram": _meminfo_gb("MemTotal"), "ram_frei": _meminfo_gb("MemAvailable"),
            "vram": _vram_gb(), "platz": platz}


def modell_eignung(groesse_gb, hw, installiert=False):
    """Bewertet ein Modell: »gpu« (passt in den Grafikspeicher), »cpu« (läuft im Arbeitsspeicher, langsamer),
    »zu_gross« (Arbeitsspeicher reicht nicht), »kein_platz« (Festplatte reicht nicht zum Laden) oder
    »unbekannt« (Hardware nicht ermittelbar). Bereits installierte Modelle brauchen keinen freien Platz."""
    bedarf = groesse_gb * 1.2 + 0.5   # Modell + Kontext/Zwischenspeicher
    if hw.get("vram") and bedarf <= hw["vram"]:
        eignung = "gpu"
    elif hw.get("ram"):
        eignung = "cpu" if bedarf <= hw["ram"] * 0.85 else "zu_gross"
    else:
        return "unbekannt"
    if eignung != "zu_gross" and not installiert and hw.get("platz") is not None and groesse_gb * 1.1 > hw["platz"]:
        return "kein_platz"
    return eignung


def modell_vorschlaege(hw, installiert=()):
    """Katalog-Modelle samt bereits installierter fremder Modelle, bewertet für diesen Rechner.
    Rückgabe: Liste von (Name, Größe in GB oder None, Beschreibung, Eignung, installiert), geeignete zuerst,
    innerhalb einer Gruppe das größte (genaueste) Modell zuerst."""
    vorhanden = {ollama_modellname(m) for m in installiert}
    zeilen, bekannt = [], set()
    for name, gb, text in MODELL_KATALOG:
        ist = ollama_modellname(name) in vorhanden
        bekannt.add(ollama_modellname(name))
        zeilen.append((name, gb, text, modell_eignung(gb, hw, ist), ist))
    for m in sorted(vorhanden - bekannt):
        zeilen.append((m, None, "", "unbekannt", True))
    rang = {"gpu": 0, "cpu": 1, "unbekannt": 2, "kein_platz": 3, "zu_gross": 4}
    zeilen.sort(key=lambda z: (rang[z[3]], -(z[1] or 0)))
    return zeilen


def ollama_server_version(url, timeout=3):
    """Version des laufenden Ollama-Servers (None, wenn nicht erreichbar)."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/version", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return _versions_tupel(data.get("version", ""))


def _systemd_dienst_aktiv(name):
    try:
        return subprocess.run(["systemctl", "is-active", "--quiet", name],
                              capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _ollama_serve_prozesse_beenden(log):
    """Beendet alle laufenden »ollama serve«-Prozesse des aktuellen Benutzers."""
    pids = []
    for eintrag in Path("/proc").iterdir():
        if not eintrag.name.isdigit() or int(eintrag.name) == os.getpid():
            continue
        try:
            args = (eintrag / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        teile = [a.decode("utf-8", "replace") for a in args if a]
        if len(teile) >= 2 and os.path.basename(teile[0]) == "ollama" and "serve" in teile[1:3]:
            pids.append(int(eintrag.name))
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    if pids:
        time.sleep(0.8)
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        log(_("{n} laufende(n) Ollama-Server beendet.", n=len(pids)))
    return len(pids)


def ollama_server_neustart(binary, url, log, abbruch):
    """Startet den lokalen Ollama-Server neu, damit eine neu installierte Version wirksam wird."""
    teile = urllib.parse.urlparse(url)
    host = teile.hostname or "localhost"
    if host not in ("localhost", "127.0.0.1"):
        raise RuntimeError(_("Ollama läuft unter {url}; entfernte Server werden nicht automatisch neu gestartet.", url=url))
    if shutil.which("systemctl") and _systemd_dienst_aktiv("ollama"):
        if os.geteuid() == 0:
            prefix = []
        elif shutil.which("pkexec"):
            prefix = ["pkexec"]
        else:
            raise RuntimeError(_("Zum Neustart des Ollama-Systemdienstes fehlt pkexec."))
        log(_("Starte Ollama-Systemdienst neu …"))
        r = subprocess.run(prefix + ["systemctl", "restart", "ollama"], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(_("systemctl restart ollama fehlgeschlagen: {fehler}", fehler=r.stderr.strip()[:300]))
    else:
        ollama_lokalen_server_beenden(log)
        _ollama_serve_prozesse_beenden(log)
        ollama_server_starten(binary, url, log, abbruch)
        return
    for __ in range(60):
        if abbruch():
            raise RuntimeError(_("Abgebrochen."))
        if ollama_modelle(url, timeout=1) is not None:
            return
        time.sleep(0.5)
    raise RuntimeError(_("Ollama-Server nach Neustart nicht erreichbar."))


def lokale_ki_bereit(cfg):
    modelle = ollama_modelle(cfg["ollama"]["url"], timeout=2)
    return modelle is not None and ollama_modellname(cfg["ollama"]["model"]) in modelle


def datei_laden(url, ziel, progress, abbruch):
    req = urllib.request.Request(url, headers={"User-Agent": f"kifix/{VERSION}"})
    with urllib.request.urlopen(req, timeout=30) as resp, open(ziel, "wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            if abbruch():
                raise RuntimeError(_("Abgebrochen."))
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            progress(int(done * 100 / total) if total else -1,
                     _("Ollama wird geladen … {mb}", mb=mb(done)) + (f" / {mb(total)}" if total else ""))


def ollama_installieren(log, progress, abbruch, vor_austausch=None):
    """Lädt die neueste Ollama-Version von ollama.com und entpackt sie ohne Root nach
    ~/.local/share/kifix/ollama. Entpackt wird zuerst in einen Zwischenordner; die laufende Installation
    wird erst ersetzt, wenn alles fehlerfrei da ist (vor_austausch wird unmittelbar davor aufgerufen)."""
    arch = OLLAMA_ARCH.get(platform.machine())
    if arch is None:
        raise RuntimeError(_("Für die Architektur {arch} gibt es kein Ollama-Paket.", arch=platform.machine()))
    if not shutil.which("tar"):
        raise RuntimeError(_("Das Programm »tar« fehlt."))
    hat_zstd = bool(shutil.which("zstd"))
    OLLAMA_DIR.mkdir(parents=True, exist_ok=True)
    staging = OLLAMA_DIR / "_neu"
    letzter = None
    for ext in (["tar.zst", "tgz"] if hat_zstd else ["tgz", "tar.zst"]):
        if ext == "tar.zst" and not hat_zstd:
            raise RuntimeError(_("Zum Entpacken fehlt »zstd« (Arch: sudo pacman -S zstd).") +
                               (_(" Download als .tgz scheiterte: {grund}", grund=letzter) if letzter else ""))
        url = OLLAMA_DOWNLOAD.format(arch=arch, ext=ext)
        archiv = OLLAMA_DIR / f"download.{ext}"
        log(_("Lade {url}", url=url))
        try:
            datei_laden(url, archiv, progress, abbruch)
        except urllib.error.HTTPError as e:
            letzter = f"HTTP {e.code}"
            log(f"{url}: {letzter}")
            archiv.unlink(missing_ok=True)
            continue
        except urllib.error.URLError as e:
            archiv.unlink(missing_ok=True)
            raise RuntimeError(_("Download nicht möglich (keine Internetverbindung?): {grund}", grund=e.reason)) from e
        except BaseException:
            archiv.unlink(missing_ok=True)
            raise
        try:
            progress(-1, _("Ollama wird entpackt …"))
            shutil.rmtree(staging, ignore_errors=True)
            staging.mkdir(parents=True)
            r = subprocess.run(["tar", "--zstd" if ext == "tar.zst" else "-z", "-xf", str(archiv),
                                "-C", str(staging)], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(_("Entpacken fehlgeschlagen: {fehler}", fehler=r.stderr.strip()[:300]))
            if not (staging / "bin" / "ollama").exists():
                raise RuntimeError(_("Das heruntergeladene Archiv enthält kein bin/ollama."))
            if abbruch():
                raise RuntimeError(_("Abgebrochen."))
            progress(-1, _("Neue Ollama-Version wird integriert …"))
            if vor_austausch:
                vor_austausch()
            for eintrag in list(staging.iterdir()):
                ziel = OLLAMA_DIR / eintrag.name
                if ziel.is_symlink() or ziel.is_file():
                    ziel.unlink()
                elif ziel.exists():
                    shutil.rmtree(ziel)
                shutil.move(str(eintrag), str(ziel))
        finally:
            archiv.unlink(missing_ok=True)
            shutil.rmtree(staging, ignore_errors=True)
        binary = OLLAMA_DIR / "bin" / "ollama"
        binary.chmod(0o755)
        return str(binary)
    raise RuntimeError(_("Ollama-Download fehlgeschlagen ({grund}).", grund=letzter))


def _versions_tupel(text):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def _ist_kifix_ollama(binary):
    """True, wenn das Programm aus der kifix-eigenen Installation stammt (nur die wird aktualisiert –
    eine per Paketmanager installierte Version bleibt Sache des Paketmanagers)."""
    return os.path.realpath(binary).startswith(os.path.realpath(OLLAMA_DIR) + os.sep)


def ollama_installierte_version(binary):
    try:
        env = dict(os.environ, OLLAMA_HOST="127.0.0.1:1")  # kein Server nötig – es zählt die Client-Version
        r = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=15, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    text = r.stdout + "\n" + r.stderr
    m = re.search(r"client version is\s+v?(\d+\.\d+\.\d+)", text)
    return _versions_tupel(m.group(1) if m else text)


def ollama_neueste_version(timeout=6):
    """Neueste veröffentlichte Ollama-Version (GitHub); None, wenn nicht ermittelbar (z. B. offline)."""
    req = urllib.request.Request("https://api.github.com/repos/ollama/ollama/releases/latest",
                                 headers={"User-Agent": f"kifix/{VERSION}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return _versions_tupel(json.loads(resp.read().decode("utf-8")).get("tag_name", ""))
    except Exception:
        return None


def ollama_system_version_zu_alt(binary, mindest=MINDEST_OLLAMA_VERSION):
    """True, wenn eine systemweite Ollama-Installation älter als die Mindestversion ist.
    Reine Leseoperation – es wird nichts verändert."""
    if binary is None or _ist_kifix_ollama(binary):
        return False
    version = ollama_installierte_version(binary)
    if version is None:
        return False  # nicht ermittelbar – nicht automatisch handeln
    return version < mindest


def ollama_system_aktualisieren(log, progress, abbruch, url=None):
    """Aktualisiert eine systemweite Ollama-Installation auf die neueste Version über pkexec
    (grafische Passwortabfrage). Gibt den Pfad zur (neuen) Binärdatei zurück."""
    if not shutil.which("pkexec"):
        raise RuntimeError(_(
            "pkexec fehlt. Bitte im Terminal aktualisieren:\n\n  {befehl}\n  sudo systemctl restart ollama\n\n"
            "Danach kifix neu starten.", befehl=OLLAMA_INSTALL_CMD))
    if not shutil.which("curl"):
        raise RuntimeError(_("»curl« fehlt – bitte installieren (Arch: sudo pacman -S curl)."))
    progress(-1, _("Systemweite Ollama-Installation wird aktualisiert (Administratorrechte) …"))
    log(_("Starte Aktualisierung der systemweiten Ollama-Installation (Administratorrechte) …"))
    r = subprocess.run(
        ["pkexec", "sh", "-c", OLLAMA_INSTALL_CMD],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for zeile in (r.stdout or "").splitlines()[-40:]:
        if zeile.strip():
            log(zeile)
    if r.returncode != 0:
        if r.returncode in (126, 127):
            raise RuntimeError(_("Authentifizierung abgebrochen oder pkexec nicht verfügbar."))
        raise RuntimeError(_("Aktualisierung fehlgeschlagen (Code {rc}).", rc=r.returncode))
    log(_("Systemweite Ollama-Installation aktualisiert."))
    # Server neu starten, damit die neue Binärdatei wirksam wird
    progress(-1, _("Ollama-Server wird neu gestartet …"))
    if shutil.which("systemctl") and _systemd_dienst_aktiv("ollama"):
        r2 = subprocess.run(["pkexec", "systemctl", "restart", "ollama"],
                            capture_output=True, text=True)
        if r2.returncode != 0:
            log(_("systemctl restart ollama: {fehler}", fehler=r2.stderr.strip()[:200]))
    else:
        _ollama_serve_prozesse_beenden(log)
    if url:
        for __ in range(120):
            if abbruch():
                raise RuntimeError(_("Abgebrochen."))
            if ollama_modelle(url, timeout=1) is not None:
                break
            time.sleep(0.5)
    binary = ollama_binary()
    version = ollama_installierte_version(binary) if binary else None
    if version and version < MINDEST_OLLAMA_VERSION:
        raise RuntimeError(_(
            "Aktualisierung hat nicht auf die Mindestversion {mindest} geführt (installiert: {version}). "
            "Bitte manuell im Terminal aktualisieren:\n\n  {befehl}\n  sudo systemctl restart ollama",
            mindest=ollama_version_text(MINDEST_OLLAMA_VERSION), version=ollama_version_text(version),
            befehl=OLLAMA_INSTALL_CMD))
    return binary


def ollama_lokalen_server_beenden(log):
    """Beendet einen laufenden, von kifix gestarteten Ollama-Server. Gibt die Anzahl beendeter Server zurück."""
    wurzel = os.path.realpath(OLLAMA_DIR) + os.sep
    pids = []
    for eintrag in Path("/proc").iterdir():
        if not eintrag.name.isdigit() or int(eintrag.name) == os.getpid():
            continue
        try:
            exe = os.path.realpath(os.readlink(eintrag / "exe"))
            args = (eintrag / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        if exe.startswith(wurzel) and b"serve" in args[1:3]:
            pids.append(int(eintrag.name))

    def lebt(pid):
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    for __ in range(30):
        if not any(lebt(p) for p in pids):
            break
        time.sleep(0.5)
    for pid in pids:
        if lebt(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    if pids:
        log(_("Alter Ollama-Server beendet."))
    return len(pids)


def ollama_update_status():
    """Reine Leseoperation: (Binary, installierte Version, neueste Version, kifix-eigene Installation?)."""
    binary = ollama_binary()
    if binary is None:
        return None, None, None, False
    return binary, ollama_installierte_version(binary), ollama_neueste_version(), _ist_kifix_ollama(binary)


def ollama_update_pruefen(cfg, log, progress, abbruch):
    """Vergleicht die installierte mit der neuesten Ollama-Version und aktualisiert bei Bedarf die
    kifix-eigene Installation. Gibt die neue Versionsnummer (str) zurück oder None, wenn nichts zu tun war."""
    binary = ollama_binary()
    if binary is None:
        return None
    if not _ist_kifix_ollama(binary):
        log(_("Ollama-Update übersprungen: {binary} gehört nicht zu kifix und braucht Administratorrechte "
              "(Paketmanager oder Befehl: {befehl}).", binary=binary, befehl=OLLAMA_INSTALL_CMD))
        return None
    progress(-1, _("Prüfe auf neue Ollama-Version …"))
    aktuell = ollama_installierte_version(binary)
    neueste = ollama_neueste_version()
    if aktuell is None or neueste is None:
        log(_("Ollama-Version nicht ermittelbar (offline?) – Update-Prüfung übersprungen."))
        return None
    if neueste <= aktuell:
        log(_("Ollama ist aktuell ({version}).", version=ollama_version_text(aktuell)))
        return None
    alt, neu = ollama_version_text(aktuell), ollama_version_text(neueste)
    log(_("Neue Ollama-Version {neu} verfügbar (installiert: {alt}) – Update …", neu=neu, alt=alt))
    url, modell = cfg["ollama"]["url"], cfg["ollama"]["model"]
    server_lief = ollama_modelle(url, timeout=1) is not None
    beendet = [0]

    def vor_austausch():
        if server_lief:
            beendet[0] = ollama_lokalen_server_beenden(log)

    binary = ollama_installieren(log, progress, abbruch, vor_austausch=vor_austausch)
    log(_("Ollama {neu} integriert.", neu=neu))
    if beendet[0]:
        progress(-1, _("Ollama-Server wird neu gestartet …"))
        ollama_server_starten(binary, url, log, abbruch)
        ollama_aufwaermen(url, modell)
    return neu


def ollama_server_starten(binary, url, log, abbruch):
    teile = urllib.parse.urlparse(url)
    host = teile.hostname or "localhost"
    if host not in ("localhost", "127.0.0.1"):
        raise RuntimeError(_("Ollama unter {url} ist nicht erreichbar (entfernte Server werden nicht automatisch gestartet).", url=url))
    env = os.environ.copy()
    env["OLLAMA_HOST"] = f"{host}:{teile.port or 11434}"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logdatei = DATA_DIR / "ollama.log"
    with open(logdatei, "ab") as lf:
        subprocess.Popen([binary, "serve"], stdin=subprocess.DEVNULL, stdout=lf, stderr=lf,
                         start_new_session=True, env=env)
    log(_("Ollama-Server gestartet, warte auf Bereitschaft …"))
    for __ in range(80):
        if abbruch():
            raise RuntimeError(_("Abgebrochen."))
        if ollama_modelle(url, timeout=1) is not None:
            return
        time.sleep(0.5)
    raise RuntimeError(_("Ollama-Server startet nicht – siehe {datei}", datei=logdatei))


def ollama_modell_laden(url, modell, log, progress, abbruch):
    req = urllib.request.Request(
        url.rstrip("/") + "/api/pull",
        data=json.dumps({"model": modell, "name": modell, "stream": True}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    letzter = ""
    with urllib.request.urlopen(req, timeout=120) as resp:
        for zeile in resp:
            if abbruch():
                raise RuntimeError(_("Abgebrochen."))
            try:
                d = json.loads(zeile)
            except ValueError:
                continue
            if d.get("error"):
                raise RuntimeError(_("Modell {modell}: {fehler}", modell=modell, fehler=d['error']))
            status = d.get("status", "")
            total, done = d.get("total"), d.get("completed")
            if total and done is not None:
                progress(int(done * 100 / total), _("Modell {modell} wird geladen … {fertig} / {gesamt}", modell=modell, fertig=mb(done), gesamt=mb(total)))
            else:
                progress(-1, _("Modell {modell}: {status}", modell=modell, status=status))
            if status != letzter:
                log(status)
                letzter = status


def ollama_aufwaermen(url, modell):
    """Lädt das Modell in den Speicher, damit die erste Analyse nicht lange wartet (Fehler egal)."""
    try:
        http_post_json(url.rstrip("/") + "/api/generate", {},
                       {"model": modell, "prompt": "", "stream": False, "keep_alive": "30m"}, 180)
    except Exception:
        pass


def setup_lokale_ki(cfg, log, progress, abbruch):
    """Stellt sicher: Ollama installiert, Server läuft, Modell vorhanden. Gibt eine Statusmeldung zurück."""
    url, modell = cfg["ollama"]["url"], cfg["ollama"]["model"]
    log(_("Prüfe lokale KI (Ollama) …"))
    binary = ollama_binary()
    if binary is None and ollama_modelle(url) is None:
        log(_("Ollama fehlt – Installation nach {ordner} (ohne Root-Rechte).", ordner=OLLAMA_DIR))
        binary = ollama_installieren(log, progress, abbruch)
        log(_("Ollama installiert."))
    elif binary:
        log(_("Ollama gefunden: {binary}", binary=binary))
        # Es wird nichts automatisch aktualisiert; Updates gibt es nur über »Ollama-Update prüfen«.
        if ollama_system_version_zu_alt(binary):
            version = ollama_installierte_version(binary)
            log(_("Hinweis: Ollama {version} ist älter als die für aktuelle Modelle empfohlene Version {mindest}. "
                  "Bei Problemen mit neuen Modellen bitte »Ollama-Update prüfen« verwenden.",
                  version=ollama_version_text(version), mindest=ollama_version_text(MINDEST_OLLAMA_VERSION)))

    modelle = ollama_modelle(url)
    if modelle is None:
        progress(-1, _("Ollama-Server wird gestartet …"))
        ollama_server_starten(binary, url, log, abbruch)
        modelle = ollama_modelle(url) or []
    else:
        # Server läuft schon: prüfen, ob er zur installierten Version passt.
        client_ver = ollama_installierte_version(binary) if binary else None
        server_ver = ollama_server_version(url)
        if client_ver and server_ver and server_ver < client_ver:
            log(_("Laufender Ollama-Server ist älter ({server}) als die installierte Version ({client}) – Neustart.",
                  server=ollama_version_text(server_ver), client=ollama_version_text(client_ver)))
            ollama_server_neustart(binary, url, log, abbruch)
            modelle = ollama_modelle(url) or []

    if ollama_modellname(modell) not in modelle:
        log(_("Modell {modell} fehlt – einmaliger Download (mehrere GB).", modell=modell))
        try:
            ollama_modell_laden(url, modell, log, progress, abbruch)
        except RuntimeError as e:
            if re.search(r"(?i)newer version|neuere version", str(e)) and binary:
                log(_("Server lehnt Modell wegen veralteter Version ab – Neustart und zweiter Versuch …"))
                ollama_server_neustart(binary, url, log, abbruch)
                ollama_modell_laden(url, modell, log, progress, abbruch)
            else:
                raise
        log(_("Modell geladen."))
    progress(-1, _("Modell wird in den Speicher geladen …"))
    ollama_aufwaermen(url, modell)
    progress(100, _("Fertig."))
    return _("Lokale KI bereit ({modell}).", modell=modell)

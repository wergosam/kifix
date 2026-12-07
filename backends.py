"""KI-Backends (Ollama, Anthropic, OpenAI-kompatibel), API-Keys und Antwort-Auswertung."""

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from .fremdbefehl import bereinige_befehle
from .i18n import _, ki_prompt
from .konfig import PRUEF_PROMPT, REDACT, RISKANT, SYSTEM_PROMPT, VERSION
from .netz import http_post_json, http_post_zeilen
from .ollama import ollama_modelle, ollama_modellname
from .system import system_info

try:  # optional: API-Keys im Passwortspeicher (KDE Wallet / Secret Service) statt im Klartext
    import keyring as _keyring
except Exception:  # nicht installiert: Keys bleiben in config.json (Rechte 600)
    _keyring = None


def redact(text):
    for pattern, repl in REDACT:
        text = pattern.sub(repl, text)
    return text


def tail(text, limit):
    text = text.strip()
    if len(text) <= limit:
        return text
    return "[… gekürzt …]\n" + text[-limit:]


def build_user_message(cmd, rc, out, err, limit, cwd, attempts, gemischt=False, kontext="", frage=""):
    parts = [
        f"Befehl: {redact(cmd)}" if cmd else "Befehl: (unbekannt)",
        f"Exit-Code: {rc}" if rc is not None else "Exit-Code: (unbekannt)",
        f"System: {system_info()}; Benutzer: {'root' if os.geteuid() == 0 else 'normaler Benutzer (kein root)'}; "
        f"Arbeitsverzeichnis: {cwd}",
    ]
    # frühere Versuche ohne Dopplungen und ohne den aktuellen Befehl (der steht schon oben)
    frueher = list(dict.fromkeys((c, r) for c, r in attempts if c != cmd))
    if frueher:
        parts.append("Bereits erfolglos versucht (nicht wiederholen):\n" +
                     "\n".join(f"- {redact(c)} (Exit-Code {r})" for c, r in frueher))
    if kontext:
        parts.append(redact(kontext))
    if frage.strip():
        parts.append("Frage des Nutzers zur Ausgabe: " + redact(frage.strip()[:1000]))
    if err.strip():
        label = "Ausgabe des Befehls (stdout und stderr gemischt, Ende)" if gemischt else "Fehlerausgabe (stderr)"
        parts.append(f"{label}:\n" + redact(tail(err, limit)))
    if out.strip():
        parts.append("Standardausgabe (stdout, Ende):\n" + redact(tail(out, limit // 2)))
    return "\n\n".join(parts)




KEYRING_DIENST = "kifix"


_key_cache = {}


def passwortspeicher_verfuegbar():
    """True, wenn das Python-Paket »keyring« und ein echter Passwortspeicher (z. B. KWallet) vorhanden sind."""
    if _keyring is None:
        return False
    try:
        return getattr(_keyring.get_keyring(), "priority", 0) > 0
    except Exception:
        return False


def geheimnis_lesen(name):
    if name in _key_cache:
        return _key_cache[name]
    wert = ""
    if _keyring is not None:
        try:
            wert = _keyring.get_password(KEYRING_DIENST, name) or ""
        except Exception:
            wert = ""
    _key_cache[name] = wert
    return wert


def geheimnis_speichern(name, wert):
    """Legt den Wert im Passwortspeicher ab; False, wenn das nicht möglich ist."""
    if _keyring is None or not passwortspeicher_verfuegbar():
        return False
    try:
        _keyring.set_password(KEYRING_DIENST, name, wert)
    except Exception:
        return False
    _key_cache[name] = wert
    return True


def geheimnis_loeschen(name):
    _key_cache.pop(name, None)
    if _keyring is not None:
        try:
            _keyring.delete_password(KEYRING_DIENST, name)
        except Exception:
            pass


def anthropic_key_name(cfg):
    return "anthropic"


def openai_key_name(cfg):
    return "openai-" + cfg["openai"].get("name", "online")


def anthropic_key(cfg):
    acfg = cfg["anthropic"]
    return (acfg.get("api_key") or geheimnis_lesen(anthropic_key_name(cfg))
            or os.environ.get(acfg["api_key_env"], ""))


def ask_anthropic(cfg, user_msg, system=SYSTEM_PROMPT):
    system = ki_prompt(system)
    acfg = cfg["anthropic"]
    key = anthropic_key(cfg)
    if not key:
        raise RuntimeError(_(
            "Kein API-Key gefunden. Entweder Umgebungsvariable {var} setzen "
            "(und das Programm aus diesem Terminal starten) oder den Key in den Einstellungen "
            "eintragen – oder auf Ollama (lokal) wechseln.", var=acfg['api_key_env']))
    data = http_post_json(
        "https://api.anthropic.com/v1/messages",
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
        {"model": acfg["model"], "max_tokens": 1500, "system": system,
         "messages": [{"role": "user", "content": user_msg}]},
        cfg["timeout"],
    )
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def openai_key(cfg):
    ocfg = cfg["openai"]
    return (ocfg.get("api_key") or geheimnis_lesen(openai_key_name(cfg))
            or os.environ.get(ocfg["api_key_env"], ""))


def ollama_fallback_bereit(cfg):
    """True, wenn die lokale KI sofort antworten kann (Server läuft, Modell ist installiert)."""
    modelle = ollama_modelle(cfg["ollama"]["url"], timeout=2)
    return modelle is not None and ollama_modellname(cfg["ollama"]["model"]) in modelle


def fehler_mit_hinweis(text):
    """Hängt an bekannte Fehler des Online-Dienstes einen konkreten Lösungstipp an."""
    t = text.lower()
    tipp = ""
    if "model_not_found" in t or "does not exist" in t or ("404" in t and "model" in t):
        tipp = _("Das Modell gibt es beim Anbieter vermutlich nicht mehr. In den Einstellungen (Strg+,) mit "
                 "»Modelle abrufen …« ein aktuelles Modell wählen.")
    elif "http 401" in t or "invalid api key" in t or "invalid_api_key" in t:
        tipp = _("Der API-Key wurde abgelehnt. In den Einstellungen (Strg+,) neu eintragen.")
    elif "http 429" in t or "rate limit" in t or "rate_limit" in t:
        tipp = _("Das Limit des Dienstes ist erreicht. Später erneut versuchen oder die lokale KI nutzen.")
    return _("{text}\n\nTipp: {tipp}", text=text, tipp=tipp) if tipp else text


def kurzgrund(text, n=110):
    erste = text.strip().splitlines()[0] if text.strip() else _("unbekannter Fehler")
    return erste if len(erste) <= n else erste[:n - 1] + "…"


def openai_modelle(cfg):
    """Fragt beim Online-Dienst die aktuell verfügbaren Modelle ab (GET /models)."""
    ocfg = cfg["openai"]
    key = openai_key(cfg)
    if not key:
        raise RuntimeError(_("Kein API-Key gefunden (Variable {var} oder Einstellungen).", var=ocfg['api_key_env']))
    req = urllib.request.Request(
        ocfg["url"].rstrip("/") + "/models",
        headers={"Authorization": f"Bearer {key}", "User-Agent": f"kifix/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:300]}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(_("Verbindung fehlgeschlagen: {grund}", grund=e.reason)) from e
    ids = sorted({m.get("id", "") for m in data.get("data", []) if m.get("id")})
    kein_chat = re.compile(r"(?i)whisper|tts|orpheus|playai|guard|embed|moderation|transcri")
    return [i for i in ids if not kein_chat.search(i)] or ids


def ask_openai(cfg, user_msg, system=SYSTEM_PROMPT):
    system = ki_prompt(system)
    ocfg = cfg["openai"]
    key = openai_key(cfg)
    if not key:
        raise RuntimeError(_(
            "Kein API-Key gefunden. Entweder Umgebungsvariable {var} setzen "
            "(und kifix aus diesem Terminal starten) oder den Key in den Einstellungen eintragen.", var=ocfg['api_key_env']))
    data = http_post_json(
        ocfg["url"].rstrip("/") + "/chat/completions",
        {"Authorization": f"Bearer {key}"},
        {"model": ocfg["model"], "max_tokens": 1500, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user_msg}]},
        cfg["timeout"],
    )
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(_("Unerwartete Antwort des Dienstes: {antwort}", antwort=str(data)[:300])) from e


def keep_alive_wert(text):
    """Wert für den Ollama-Parameter keep_alive: Dauer als Text ("10m") oder -1 (= nie entladen)."""
    t = str(text or "10m").strip()
    return -1 if t in ("-1", "immer") else t


def keep_alive_sekunden(text):
    """Dauer in Sekunden; None = unbegrenzt."""
    t = str(text or "10m").strip().lower()
    if t in ("-1", "immer"):
        return None
    m = re.fullmatch(r"(\d+)\s*([smh]?)", t)
    if not m:
        return 300
    return int(m.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600}[m.group(2)]


def ollama_vorwaermen(cfg):
    """Lädt das Ollama-Modell mit einer leeren Anfrage in den Speicher; False, wenn Server/Modell fehlen."""
    ocfg = cfg["ollama"]
    modelle = ollama_modelle(ocfg["url"], timeout=2)
    if modelle is None or ollama_modellname(ocfg["model"]) not in modelle:
        return False
    http_post_json(ocfg["url"].rstrip("/") + "/api/generate", {},
                   {"model": ocfg["model"], "prompt": "", "stream": False,
                    "keep_alive": keep_alive_wert(ocfg.get("keep_alive"))}, 300)
    return True


def ask_ollama(cfg, user_msg, system=SYSTEM_PROMPT):
    """Fragt die lokale KI per Stream ab: das Zeitlimit gilt für Pausen ohne Daten, nicht für die Gesamtdauer.

    »think« ist aus: Denkmodelle (z. B. qwen3) würden sonst minutenlang »nachdenken«, bevor die erste Zeile der
    Antwort kommt, und die Analyse würde ins Zeitlimit laufen.
    """
    system = ki_prompt(system)
    ocfg = cfg["ollama"]
    teile = []
    for zeile in http_post_zeilen(
        ocfg["url"].rstrip("/") + "/api/chat", {},
        {"model": ocfg["model"], "stream": True, "format": "json", "think": False,
         "options": {"temperature": 0.2, "num_predict": 1500},   # wenig Zufall: weniger erfundene Befehle
         "keep_alive": keep_alive_wert(ocfg.get("keep_alive")),
         "messages": [{"role": "system", "content": system},
                      {"role": "user", "content": user_msg}]},
        max(int(cfg["timeout"]), 180),  # lokale Modelle sind auf der CPU deutlich langsamer
    ):
        if zeile.get("error"):
            raise RuntimeError(str(zeile["error"]))
        teile.append(zeile.get("message", {}).get("content", ""))
        if zeile.get("done"):
            break
    return "".join(teile)


CHAT_PROMPT = """Du bist ein erfahrener Linux-Kommandozeilen-Experte und hilfst dabei, gezielt den passenden Befehl zu finden.
Antworte auf Deutsch, kurz und praxisnah.

Regeln:
- Nenne zuerst den passendsten Befehl in einem Codeblock (```bash), danach eine kurze Erklärung der wichtigen Optionen.
- Höchstens 3 Befehle bzw. Varianten, keine langen Einleitungen.
- Passe die Befehle an die genannte Distribution und den Paketmanager an (z. B. pacman/yay auf Arch/Manjaro).
- Erfinde keine Optionen. Bist du unsicher, sag es und verweise auf »man <befehl>« oder »<befehl> --help«.
- Bei Befehlen, die Daten löschen, Systemdateien ändern oder Rechte rekursiv setzen, warne ausdrücklich.
- Platzhalter nur, wenn der Wert nicht bekannt ist, und dann klar kennzeichnen (z. B. DATEI).
- Packe in Codeblöcke ausschließlich ausführbare Befehle, keine Beispielausgaben.
- Steht unten eine man-Referenz zu einem Programm, halte dich an die dort genannten Optionen und erfinde keine
  anderen. Stehen unten Erfahrungen aus der Historie des Nutzers, bevorzuge diese bewährten Befehle, sofern sie zur Frage passen.
"""


CHAT_VERLAUF_MAX = 12   # so viele frühere Nachrichten (Fragen + Antworten) gehen an die KI mit


def ollama_chat_stream(cfg, messages, token, abbruch):
    """Chat mit der lokalen KI; Antwort-Teile werden live über token(text) geliefert."""
    ocfg = cfg["ollama"]
    payload = {"model": ocfg["model"], "stream": True, "messages": messages,
               "options": {"temperature": 0.2},   # wie bei der Analyse: wenig Zufall, weniger erfundene Befehle
               "keep_alive": keep_alive_wert(ocfg.get("keep_alive"))}
    req = urllib.request.Request(
        ocfg["url"].rstrip("/") + "/api/chat", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=max(int(cfg["timeout"]), 180)) as resp:
            for zeile in resp:
                if abbruch():
                    return
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    teil = json.loads(zeile.decode("utf-8"))
                except ValueError:
                    continue
                if teil.get("error"):
                    raise RuntimeError(str(teil["error"]))
                text = teil.get("message", {}).get("content", "")
                if text:
                    token(text)
                if teil.get("done"):
                    return
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {e.code}: {body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(_("Verbindung fehlgeschlagen: {grund}", grund=e.reason)) from e


def openai_chat_stream(cfg, messages, token, abbruch):
    """Chat mit einem OpenAI-kompatiblen Online-Dienst (Groq, Mistral, …); Antwort live über token(text)."""
    ocfg = cfg["openai"]
    key = openai_key(cfg)
    if not key:
        raise RuntimeError(_("Kein API-Key gefunden (Variable {var} oder Einstellungen).", var=ocfg['api_key_env']))
    payload = {"model": ocfg["model"], "stream": True, "max_tokens": 1500, "messages": messages}
    req = urllib.request.Request(
        ocfg["url"].rstrip("/") + "/chat/completions", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                 "User-Agent": f"kifix/{VERSION}", "Accept": "text/event-stream"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=max(int(cfg["timeout"]), 60)) as resp:
            for zeile in resp:
                if abbruch():
                    return
                z = zeile.decode("utf-8", errors="replace").strip()
                if not z.startswith("data:"):
                    continue
                daten = z[5:].strip()
                if daten == "[DONE]":
                    return
                try:
                    teil = json.loads(daten)
                except ValueError:
                    continue
                if teil.get("error"):
                    raise RuntimeError(str(teil["error"]))
                for wahl in teil.get("choices", []):
                    text = (wahl.get("delta") or {}).get("content")
                    if text:
                        token(text)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {e.code}: {body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(_("Verbindung fehlgeschlagen: {grund}", grund=e.reason)) from e


def anthropic_chat(cfg, messages):
    """Chat mit Anthropic (ohne Streaming): gibt die ganze Antwort auf einmal zurück."""
    acfg = cfg["anthropic"]
    key = anthropic_key(cfg)
    if not key:
        raise RuntimeError(_("Kein API-Key gefunden (Variable {var} oder Einstellungen).", var=acfg['api_key_env']))
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    data = http_post_json(
        "https://api.anthropic.com/v1/messages",
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
        {"model": acfg["model"], "max_tokens": 1500, "system": system,
         "messages": [m for m in messages if m["role"] != "system"]},
        cfg["timeout"])
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def chat_ziel_text(cfg):
    """Kurzbeschreibung, welche KI der Chat gerade nutzt."""
    try:
        backend, __ = waehle_backend(cfg)
    except RuntimeError as e:
        return str(e)
    if backend == "openai":
        o = cfg["openai"]
        return _("KI: {name} online ({modell}) – Fragen gehen an einen externen Server", name=o['name'], modell=o['model'])
    if backend == "anthropic":
        return _("KI: Anthropic online ({modell}) – Fragen gehen an einen externen Server", modell=cfg['anthropic']['model'])
    return _("KI: lokal mit Ollama ({modell})", modell=cfg['ollama']['model'])


SHELL_LABELS = {"", "bash", "sh", "shell", "zsh", "fish", "console", "terminal"}


def befehle_aus_antwort(text):
    """Holt ausführbare Befehle aus den Codeblöcken einer Chat-Antwort (Kommentare und Ausgaben bleiben draußen)."""
    befehle = []
    for m in re.finditer(r"```([A-Za-z0-9_+-]*)[ \t]*\n(.*?)```", text, re.S):
        if m.group(1).lower() not in SHELL_LABELS:
            continue
        puffer = ""
        for zeile in m.group(2).splitlines():
            z = zeile.strip()
            if not z and not puffer:
                continue
            if not puffer and z.startswith("#"):
                continue
            z = re.sub(r"^[$#]\s+", "", z) if not puffer else z
            if z.endswith("\\"):
                puffer += z[:-1].rstrip() + " "
                continue
            cmd = (puffer + z).strip()
            puffer = ""
            if cmd and cmd not in befehle:
                befehle.append(cmd)
        if puffer.strip() and puffer.strip() not in befehle:
            befehle.append(puffer.strip())
    return befehle[:5]


def parse_answer(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(_("Die KI hat keine JSON-Antwort geliefert."))
    data = json.loads(text[start:end + 1])
    befehle = []
    for item in data.get("befehle", []):
        if isinstance(item, dict) and str(item.get("befehl", "")).strip():
            cmd = str(item["befehl"]).strip()
            befehle.append({
                "befehl": cmd,
                "beschreibung": str(item.get("beschreibung", "")).strip(),
                "riskant": bool(item.get("riskant", False)) or bool(RISKANT.search(cmd)),
            })
    return str(data.get("erklaerung", "")).strip(), befehle[:3]


def waehle_backend(cfg):
    """Gibt (Backend-Name, Abfragefunktion) zurück; ohne API-Key wird auf die lokale KI ausgewichen."""
    backend = cfg["backend"]
    if (backend == "anthropic" and not anthropic_key(cfg)) or (backend == "openai" and not openai_key(cfg)):
        backend = "ollama"
    ask = {"anthropic": ask_anthropic, "openai": ask_openai, "ollama": ask_ollama}.get(backend)
    if ask is None:
        raise RuntimeError(_("Unbekanntes Backend »{name}«", name=cfg['backend']))
    return backend, ask


def bereinigte_antwort(erklaerung, befehle, fremd_erlaubt=False):
    """Wendet die Nachbearbeitung (typografische Zeichen, fremde Paketmanager) auf eine geparste KI-Antwort an.

    ``fremd_erlaubt``: Der Nutzer hat ausdrücklich nach einer anderen Distribution gefragt, deren Befehle bleiben.
    """
    from .systemprofil import system_profil
    return erklaerung, bereinige_befehle(befehle, None if fremd_erlaubt else system_profil()["familie"])


def analyse(cfg, user_msg, pruefen=False):
    """KI-Analyse; ``pruefen=True``: Ausgabe erklären/prüfen (auch ohne Fehler) mit eigenem System-Prompt."""
    backend, ask = waehle_backend(cfg)
    roh = ask(cfg, user_msg, system=PRUEF_PROMPT) if pruefen else ask(cfg, user_msg)
    return bereinigte_antwort(*parse_answer(roh))


def ki_ziel_text(cfg):
    """Menschenlesbare Beschreibung, wohin die Anfrage geht (für die KI-Details-Anzeige)."""
    try:
        backend, __ = waehle_backend(cfg)
    except RuntimeError as e:
        return _("Backend: {fehler}", fehler=e)
    hinweis = ""
    if backend != cfg["backend"]:
        hinweis = _("  (kein API-Key gefunden → automatisch lokale KI)")
    if backend == "anthropic":
        a = cfg["anthropic"]
        return (_("Backend: Anthropic (Cloud){hinweis}\nModell: {modell}\n", hinweis=hinweis, modell=a['model'])
                + _("Ziel") + ": https://api.anthropic.com/v1/messages\n"
                + _("Parameter: max_tokens=1500, Timeout {t} s", t=cfg['timeout']))
    if backend == "openai":
        o = cfg["openai"]
        return (_("Backend: {name} (Online, OpenAI-kompatibel){hinweis}\nModell: {modell}\n",
                  name=o['name'], hinweis=hinweis, modell=o['model'])
                + _("Ziel") + f": {o['url'].rstrip('/')}/chat/completions\n"
                + _("Parameter: max_tokens=1500, Timeout {t} s", t=cfg['timeout']))
    o = cfg["ollama"]
    return (_("Backend: Ollama (lokal){hinweis}\nModell: {modell}\n", hinweis=hinweis, modell=o['model'])
            + _("Ziel") + f": {o['url'].rstrip('/')}/api/chat\n"
            + _("Parameter: format=json, stream=an, think=aus, max. Pause {t} s", t=max(int(cfg['timeout']), 180)))


def braucht_lokale_ki(cfg):
    try:
        return waehle_backend(cfg)[0] == "ollama"
    except RuntimeError:
        return True

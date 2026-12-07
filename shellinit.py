"""Shell-Integration (Befehle »fx« und »fxr« für bash, zsh, fish)."""

import shlex
import shutil
import sys
from pathlib import Path

# Shell-Integration: merkt sich den letzten Befehl; »fx« öffnet die GUI damit (nur vorbelegt, nicht ausgeführt)
SHELL_INIT = {
    "bash": r'''# kifix – in ~/.bashrc einfügen:  eval "$(@KIFIX@ --init bash)"
#   fx            letzten Befehl in kifix öffnen (mit Exit-Code und Verzeichnis)
#   fxr <befehl>  Befehl ausführen; schlägt er fehl, geht die Fehlerausgabe direkt zur Analyse an kifix
#   fxa <befehl>  Befehl ausführen; die gesamte Ausgabe geht immer an kifix und wird erklärt/geprüft (auch ohne Fehler)
__kifix_hook() {
    local rc=$?
    if [ "$HISTCMD" != "$__KIFIX_N" ]; then
        __KIFIX_N=$HISTCMD
        local c
        c=$(HISTTIMEFORMAT= history 1 | sed 's/^ *[0-9]* *//')
        case "$c" in
            fx|fx\ *|fxr|fxr\ *|fxa|fxa\ *) ;;
            *) __KIFIX_CMD="$c"; __KIFIX_RC=$rc ;;
        esac
    fi
    return $rc
}
PROMPT_COMMAND="__kifix_hook${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
fx() {
    if [ -z "$__KIFIX_CMD" ]; then echo "Noch kein Befehl gemerkt."; return 1; fi
    local a=()
    [ -n "$__KIFIX_RC" ] && a=(--rc "$__KIFIX_RC")
    @KIFIX@ "${a[@]}" --cwd "$PWD" -- "$__KIFIX_CMD" >/dev/null 2>&1 &
    disown
}
fxr() {
    if [ $# -eq 0 ]; then echo "Aufruf: fxr <befehl …>   (zusammengesetzte Befehle: fxr bash -c '…')"; return 2; fi
    local f rc c
    f=$(mktemp "${TMPDIR:-/tmp}/kifix-XXXXXX") || return 1
    "$@" 2> >(tee "$f" >&2)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        sleep 0.1
        c=$(printf '%q ' "$@")
        @KIFIX@ --rc "$rc" --cwd "$PWD" --fehler-datei "$f" -- "${c% }" >/dev/null 2>&1 &
        disown
        ( sleep 30; rm -f "$f" ) >/dev/null 2>&1 &
        disown
    else
        rm -f "$f"
    fi
    return "$rc"
}
fxa() {
    if [ $# -eq 0 ]; then echo "Aufruf: fxa <befehl …>   (zusammengesetzte Befehle: fxa bash -c '…')"; return 2; fi
    local f rc c
    f=$(mktemp "${TMPDIR:-/tmp}/kifix-XXXXXX") || return 1
    "$@" > >(tee "$f") 2>&1
    rc=$?
    sleep 0.2
    c=$(printf '%q ' "$@")
    @KIFIX@ --pruefen --rc "$rc" --cwd "$PWD" --fehler-datei "$f" -- "${c% }" >/dev/null 2>&1 &
    disown
    ( sleep 30; rm -f "$f" ) >/dev/null 2>&1 &
    disown
    return "$rc"
}
''',
    "zsh": r'''# kifix – in ~/.zshrc einfügen:  eval "$(@KIFIX@ --init zsh)"
#   fx            letzten Befehl in kifix öffnen (mit Exit-Code und Verzeichnis)
#   fxr <befehl>  Befehl ausführen; schlägt er fehl, geht die Fehlerausgabe direkt zur Analyse an kifix
#   fxa <befehl>  Befehl ausführen; die gesamte Ausgabe geht immer an kifix und wird erklärt/geprüft (auch ohne Fehler)
__kifix_preexec() {
    case "$1" in
        fx|fx\ *|fxr|fxr\ *|fxa|fxa\ *) __KIFIX_NEU= ;;
        *) __KIFIX_NEU="$1" ;;
    esac
}
__kifix_precmd() {
    local rc=$?
    if [[ -n "$__KIFIX_NEU" ]]; then __KIFIX_CMD="$__KIFIX_NEU"; __KIFIX_RC=$rc; __KIFIX_NEU=; fi
    return $rc
}
autoload -Uz add-zsh-hook
add-zsh-hook preexec __kifix_preexec
precmd_functions=(__kifix_precmd ${precmd_functions:#__kifix_precmd})
fx() {
    if [[ -z "$__KIFIX_CMD" ]]; then echo "Noch kein Befehl gemerkt."; return 1; fi
    local a=()
    [[ -n "$__KIFIX_RC" ]] && a=(--rc "$__KIFIX_RC")
    @KIFIX@ "${a[@]}" --cwd "$PWD" -- "$__KIFIX_CMD" >/dev/null 2>&1 &!
}
fxr() {
    if (( $# == 0 )); then echo "Aufruf: fxr <befehl …>   (zusammengesetzte Befehle: fxr bash -c '…')"; return 2; fi
    local f rc c
    f=$(mktemp "${TMPDIR:-/tmp}/kifix-XXXXXX") || return 1
    "$@" 2> >(tee "$f" >&2)
    rc=$?
    if (( rc != 0 )); then
        sleep 0.1
        c="${(j: :)${(q)@}}"
        @KIFIX@ --rc "$rc" --cwd "$PWD" --fehler-datei "$f" -- "$c" >/dev/null 2>&1 &!
        ( sleep 30; rm -f "$f" ) >/dev/null 2>&1 &!
    else
        rm -f "$f"
    fi
    return $rc
}
fxa() {
    if (( $# == 0 )); then echo "Aufruf: fxa <befehl …>   (zusammengesetzte Befehle: fxa bash -c '…')"; return 2; fi
    local f rc c
    f=$(mktemp "${TMPDIR:-/tmp}/kifix-XXXXXX") || return 1
    "$@" > >(tee "$f") 2>&1
    rc=$?
    sleep 0.2
    c="${(j: :)${(q)@}}"
    @KIFIX@ --pruefen --rc "$rc" --cwd "$PWD" --fehler-datei "$f" -- "$c" >/dev/null 2>&1 &!
    ( sleep 30; rm -f "$f" ) >/dev/null 2>&1 &!
    return $rc
}
''',
    "fish": r'''# kifix – in ~/.config/fish/config.fish einfügen:  @KIFIX@ --init fish | source
#   fx   letzten Befehl in kifix öffnen (mit Exit-Code und Verzeichnis)
function __kifix_pre --on-event fish_preexec
    if string match -qr '^fxr?( |$)' -- $argv[1]
        set -g __KIFIX_NEU ''
    else
        set -g __KIFIX_NEU $argv[1]
    end
end
function __kifix_post --on-event fish_postexec
    set -l rc $status
    if test -n "$__KIFIX_NEU"
        set -g __KIFIX_CMD $__KIFIX_NEU
        set -g __KIFIX_RC $rc
        set -g __KIFIX_NEU ''
    end
end
function fx
    if test -z "$__KIFIX_CMD"
        echo "Noch kein Befehl gemerkt."
        return 1
    end
    @KIFIX@ --rc "$__KIFIX_RC" --cwd "$PWD" -- "$__KIFIX_CMD" >/dev/null 2>&1 &
    disown
end
''',
}


def kifix_befehl():
    """Befehl, mit dem die Shell-Funktionen kifix aufrufen: installiertes »kifix«, sonst kifix.py aus dem Quellordner."""
    if shutil.which("kifix"):
        return "kifix"
    start = Path(__file__).resolve().parent.parent / "kifix.py"
    return shlex.join([sys.executable, str(start)])


def shell_init(shell):
    """Shell-Integration für »bash«, »zsh« oder »fish« als Text."""
    return SHELL_INIT[shell].replace("@KIFIX@", kifix_befehl())

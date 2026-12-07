from kifix.backends import build_user_message, redact, tail
from kifix.datenbank import clean_for_ai, fehler_signatur, programm_von
from kifix.konfig import RISKANT


def test_redact_entfernt_passwoerter_und_tokens():
    assert "geheim123" not in redact("mysql --password=geheim123 -u root")
    assert "geheim123" not in redact("curl -H 'Authorization: geheim123' https://x")
    assert "ghp_" not in redact("export T=ghp_abcdefghijklmnopqrstuvwxyz1234")
    assert "sk-abcdefghijklmnopqrstu" not in redact("key sk-abcdefghijklmnopqrstu rest")


def test_redact_entfernt_passwort_in_url():
    text = redact("git clone https://benutzer:meinpasswort@example.org/repo.git")
    assert "meinpasswort" not in text
    assert "benutzer" in text


def test_redact_laesst_normalen_text_unveraendert():
    assert redact("ls -la /usr/bin") == "ls -la /usr/bin"


def test_tail_kuerzt_von_vorn():
    gekuerzt = tail("abcdefghij", 4)
    assert gekuerzt.endswith("ghij") and "gekürzt" in gekuerzt and "abcdef" not in gekuerzt
    assert tail("  kurz  ", 100) == "kurz"


def test_programm_von_ueberspringt_sudo_und_variablen():
    assert programm_von("sudo pacman -Syu") == "pacman"
    assert programm_von("LANG=C sudo -u root env FOO=1 /usr/bin/ls -l") == "ls"
    assert programm_von("") == ""


def test_programm_von_mit_kaputten_anfuehrungszeichen():
    assert programm_von("echo 'offen") == "echo"


def test_fehler_signatur_ist_ortsunabhaengig():
    a = fehler_signatur("cp: cannot stat '/home/anna/a.txt': No such file or directory")
    b = fehler_signatur("cp: cannot stat '/tmp/x/b42.txt': No such file or directory")
    assert a == b != ""


def test_fehler_signatur_leer():
    assert fehler_signatur("   \n ") == ""


def test_clean_for_ai_entfernt_farben_und_fortschrittsbalken():
    roh = "\x1b[31mrot\x1b[0m\nlade 10%\rlade 50%\rlade 100%\nfertig"
    assert clean_for_ai(roh) == "rot\nlade 100%\nfertig"


def test_riskante_befehle_werden_erkannt():
    for cmd in ("rm -rf /", "sudo rm datei", "dd if=/dev/zero of=/dev/sda", "chmod -R 777 /", "pacman -Rns foo",
                "git reset --hard", "mkfs.ext4 /dev/sdb1"):
        assert RISKANT.search(cmd), cmd
    for cmd in ("ls -la", "pacman -Syu", "git status", "cat datei"):
        assert not RISKANT.search(cmd), cmd


def test_build_user_message_enthaelt_alles_wichtige_und_keine_geheimnisse():
    msg = build_user_message("mysql --password=geheim123", 1, "ausgabe", "Access denied", 4000, "/home/x",
                             [("alter-versuch", 2)])
    assert "Exit-Code: 1" in msg
    assert "Access denied" in msg
    assert "alter-versuch" in msg
    assert "/home/x" in msg
    assert "geheim123" not in msg

from pathlib import Path

from kifix import systemprofil as sp

ARCH = 'NAME="Arch Linux"\nPRETTY_NAME="Arch Linux"\nID=arch\nBUILD_ID=rolling\n'
MANJARO = 'NAME="Manjaro Linux"\nPRETTY_NAME="Manjaro Linux"\nID=manjaro\nID_LIKE=arch\n'
UBUNTU = 'PRETTY_NAME="Ubuntu 24.04 LTS"\nID=ubuntu\nID_LIKE=debian\nVERSION_ID="24.04"\n'
FEDORA = 'PRETTY_NAME="Fedora Linux 41"\nID=fedora\nVERSION_ID=41\n'
OPENSUSE = 'PRETTY_NAME="openSUSE Tumbleweed"\nID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"\n'
UNBEKANNT = 'PRETTY_NAME="Meine Distro"\nID=meine\n'


def test_os_release_parsen():
    osr = sp.lese_os_release('# Kommentar\nID="arch"\nNAME=\'Arch\'\n\nkaputt\n')
    assert osr == {"ID": "arch", "NAME": "Arch"}


def test_familien():
    assert sp.familie_von(sp.lese_os_release(ARCH)) == "arch"
    assert sp.familie_von(sp.lese_os_release(MANJARO)) == "arch"
    assert sp.familie_von(sp.lese_os_release(UBUNTU)) == "debian"
    assert sp.familie_von(sp.lese_os_release(FEDORA)) == "rhel"
    assert sp.familie_von(sp.lese_os_release(UNBEKANNT)) is None


def test_desktop_erkennung():
    assert sp.desktop_erkennen({"XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "wayland"}) == ("KDE Plasma", "wayland")
    assert sp.desktop_erkennen({"XDG_CURRENT_DESKTOP": "ubuntu:GNOME", "XDG_SESSION_TYPE": "x11"}) == ("GNOME", "x11")
    assert sp.desktop_erkennen({"DESKTOP_SESSION": "xfce"}) == ("Xfce", "")
    assert sp.desktop_erkennen({"XDG_SESSION_TYPE": "tty"}) == ("", "")
    assert sp.desktop_erkennen({"XDG_CURRENT_DESKTOP": "Irgendwas"}) == ("Irgendwas", "")


def profil(os_text, vorhanden, env=None, run=lambda a, timeout=4: None, tmp=None):
    return sp.profil_erstellen(os_text, env or {}, which=lambda n: "/usr/bin/" + n if n in vorhanden else None,
                               run=run, kernel="6.1", shell="bash", systemd_pfad=tmp or Path("/nicht/da"))


def test_arch_ohne_base_devel(tmp_path):
    def run(args, timeout=4):
        if args[:2] == ["pacman", "-Sg"]:
            return "base-devel make\nbase-devel gcc\nbase-devel fakeroot\n"
        if args[:2] == ["pacman", "-Qg"]:
            return "base-devel gcc\n"
        return None
    p = profil(ARCH, {"pacman", "yay", "git", "curl", "sudo", "gcc"}, {"XDG_CURRENT_DESKTOP": "KDE"}, run, tmp_path)
    assert p["fehlende_gruppe"] == ("base-devel", ["fakeroot", "make"])
    text = sp.profil_text(p)
    assert "Arch-Familie" in text and "pacman (nativ)" in text and "yay (AUR-Helfer)" in text
    assert "KDE Plasma" in text and "Init: systemd" in text
    assert "base-devel (unvollständig: fakeroot, make)" in text
    assert "wget" in text and "make" in text.split("Nicht installiert:")[1]
    assert "nicht mit" in text and "apt" in text.split("nicht mit")[1] and "pacman/" not in text.split("nicht mit")[1]


def test_arch_vollstaendig_meldet_nichts():
    run = lambda args, timeout=4: "base-devel make\n"
    p = profil(ARCH, {"pacman", "git", "curl", "wget", "gcc", "make", "sudo"}, run=run)
    assert p["fehlende_gruppe"] is None and p["fehlende_werkzeuge"] == []
    assert "Nicht installiert" not in sp.profil_text(p)


def test_debian_ohne_build_essential():
    run = lambda args, timeout=4: "unknown ok not-installed" if args[0] == "dpkg-query" else None
    p = profil(UBUNTU, {"apt", "git"}, run=run)
    assert p["fehlende_gruppe"] == ("build-essential", [])
    assert "build-essential" in sp.profil_text(p)


def rpm_run(gruppe_ausgabe, rpms, befehl):
    """Fake für Fedora/openSUSE: Gruppenabfrage (dnf/zypper) und rpm -qa."""
    def run(args, timeout=4):
        if args[0] == befehl:
            return gruppe_ausgabe
        if args[0] == "rpm":
            return rpms
        return None
    return run


ALLE_RPMS = "gcc\ngcc-c++\nmake\nautomake\nautoconf\nlibtool\npatch\nbinutils\nbash\n"
DNF4_INSTALLIERT = "Installed Groups:\n   C Development Tools and Libraries\n   Development Tools\n"
DNF5_INSTALLIERT = "ID                 Name                  Installed\ndevelopment-tools  Development Tools     yes\n"
DNF_NUR_CDEV = "Installed Groups:\n   C Development Tools and Libraries\n"
ZYPPER_INSTALLIERT = "S  | Name        | Summary          | Type\n---+-------------+------------------+--------\ni+ | devel_basis | Base Development | pattern\n"
ZYPPER_LEER = "No matching items found.\n"
FEDORA_WERKZEUGE = {"dnf", "git", "curl", "wget", "gcc", "make", "sudo"}


def test_fedora_gruppe_installiert_dnf4_und_dnf5():
    for ausgabe in (DNF4_INSTALLIERT, DNF5_INSTALLIERT):
        p = profil(FEDORA, FEDORA_WERKZEUGE, run=rpm_run(ausgabe, ALLE_RPMS, "dnf"))
        assert p["fehlende_gruppe"] is None
        assert "Nicht installiert" not in sp.profil_text(p)


def test_fedora_ohne_development_tools():
    # »C Development Tools and Libraries« darf nicht als »Development Tools« gelten
    p = profil(FEDORA, FEDORA_WERKZEUGE, run=rpm_run(DNF_NUR_CDEV, "gcc\nmake\npatch\nbinutils\n", "dnf"))
    assert p["fehlende_gruppe"] == ("Development Tools", ["gcc-c++", "automake", "autoconf", "libtool"])
    text = sp.profil_text(p)
    assert "Development Tools (unvollständig: gcc-c++, automake, autoconf, libtool)" in text
    assert "dnf (nativ)" in text and "Fedora/RHEL-Familie" in text


def test_fedora_einzeln_nachinstalliert_gilt_als_vollstaendig():
    p = profil(FEDORA, FEDORA_WERKZEUGE, run=rpm_run(DNF_NUR_CDEV, ALLE_RPMS, "dnf"))
    assert p["fehlende_gruppe"] is None


def test_fedora_dnf_und_rpm_nicht_abfragbar():
    p = profil(FEDORA, FEDORA_WERKZEUGE)  # run liefert immer None
    assert p["fehlende_gruppe"] == ("Development Tools", [])


def test_opensuse_muster_installiert():
    p = profil(OPENSUSE, {"zypper", "git", "curl", "wget", "gcc", "make", "sudo"},
               run=rpm_run(ZYPPER_INSTALLIERT, ALLE_RPMS, "zypper"))
    assert p["familie"] == "suse" and p["fehlende_gruppe"] is None


def test_opensuse_ohne_devel_basis():
    p = profil(OPENSUSE, {"zypper", "git"}, run=rpm_run(ZYPPER_LEER, "gcc\nmake\n", "zypper"))
    assert p["fehlende_gruppe"][0] == "devel_basis"
    assert p["fehlende_gruppe"][1] == ["gcc-c++", "automake", "autoconf", "libtool", "patch", "binutils"]
    assert "devel_basis (unvollständig:" in sp.profil_text(p)


def test_unbekannte_distribution_ohne_regel_und_ohne_absturz():
    text = sp.profil_text(profil(UNBEKANNT, set()))
    assert "Meine Distro" in text and "WICHTIG" not in text and "Paketmanager: unbekannt" in text
    assert "keiner erkannt" in text


def test_leeres_os_release():
    assert sp.profil_erstellen("", {}, which=lambda n: None, run=lambda a, timeout=4: None)["name"] == "Linux"


def test_echtes_system_liefert_text_und_wird_gemerkt():
    erstes = sp.system_profil(neu=True)
    assert sp.system_profil() is erstes
    assert "Distribution:" in sp.system_profil_text()


def test_system_info_geht_an_die_ki(monkeypatch):
    from kifix import backends
    monkeypatch.setattr("kifix.system.system_profil_text", lambda: "Distribution: Testix")
    assert "Testix" in backends.build_user_message("ls", 1, "", "err", 100, "/", [])

from kifix import ollama
from kifix.ollama import MODELL_KATALOG, modell_eignung, modell_vorschlaege
from kifix.ollama import (_versions_tupel, lokale_ki_bereit, mb, ollama_modelle, ollama_modellname,
                          ollama_server_version, ollama_version_text)


def test_modellname_bekommt_latest():
    assert ollama_modellname("gemma3") == "gemma3:latest"
    assert ollama_modellname("qwen2.5-coder:7b") == "qwen2.5-coder:7b"


def test_ollama_modelle_vom_server(cfg, server):
    server.modelle = ["a:latest", "b:7b"]
    assert ollama_modelle(cfg["ollama"]["url"]) == ["a:latest", "b:7b"]


def test_ollama_modelle_ohne_server_ist_none():
    assert ollama_modelle("http://127.0.0.1:9", timeout=1) is None


def test_server_version(cfg, server):
    server.version = "0.41.2"
    assert ollama_server_version(cfg["ollama"]["url"]) == (0, 41, 2)
    assert ollama_server_version("http://127.0.0.1:9", timeout=1) is None


def test_versions_tupel():
    assert _versions_tupel("ollama version is 0.12.3") == (0, 12, 3)
    assert _versions_tupel("unbekannt") is None
    assert _versions_tupel(None) is None
    assert _versions_tupel("0.9.0") < _versions_tupel("0.40.0")


def test_version_text():
    assert ollama_version_text((0, 40, 1)) == "0.40.1"
    assert ollama_version_text(None) == "unbekannt"


def test_mb():
    assert mb(5 * 1_048_576) == "5 MB"
    assert mb(3 * (1 << 30)) == "3.0 GB"


def test_lokale_ki_bereit(cfg, server):
    assert lokale_ki_bereit(cfg) is True
    server.modelle = []
    assert lokale_ki_bereit(cfg) is False


def test_ollama_binary_findet_lokale_installation(tmp_path, monkeypatch):
    monkeypatch.setattr(ollama.shutil, "which", lambda name: None)
    monkeypatch.setattr(ollama, "OLLAMA_DIR", tmp_path / "ollama")
    assert ollama.ollama_binary() is None
    (tmp_path / "ollama" / "bin").mkdir(parents=True)
    (tmp_path / "ollama" / "bin" / "ollama").write_text("#!/bin/sh\n")
    assert ollama.ollama_binary() == str(tmp_path / "ollama" / "bin" / "ollama")


def test_modell_eignung():
    starkes_system = {"ram": 32, "vram": 12, "platz": 200}
    assert modell_eignung(4.7, starkes_system) == "gpu"
    assert modell_eignung(20.0, starkes_system) == "cpu"            # passt nicht in den Grafikspeicher, aber in den RAM
    assert modell_eignung(4.7, {"ram": 8, "vram": None, "platz": 200}) == "cpu"
    assert modell_eignung(9.0, {"ram": 8, "vram": None, "platz": 200}) == "zu_gross"
    assert modell_eignung(4.7, {"ram": 32, "vram": None, "platz": 2}) == "kein_platz"
    assert modell_eignung(4.7, {"ram": 32, "vram": None, "platz": 2}, installiert=True) == "cpu"
    assert modell_eignung(4.7, {}) == "unbekannt"


def test_modell_vorschlaege_sortiert_und_zeigt_installierte():
    hw = {"ram": 16, "vram": None, "platz": 100}
    zeilen = modell_vorschlaege(hw, ["qwen2.5-coder:7b", "eigenes-modell"])
    namen = [z[0] for z in zeilen]
    assert len(set(namen)) == len(namen)
    assert {m[0] for m in MODELL_KATALOG} <= set(namen)
    assert "eigenes-modell:latest" in namen or "eigenes-modell" in namen
    sieben = next(z for z in zeilen if z[0] == "qwen2.5-coder:7b")
    assert sieben[3] == "cpu" and sieben[4] is True
    raenge = [z[3] for z in zeilen]
    assert raenge.index("zu_gross") > raenge.index("cpu")      # geeignete Modelle stehen vor ungeeigneten
    assert not any(z[4] for z in zeilen if z[0] == "gemma3:4b")


def test_hardware_info_liefert_schluessel():
    hw = ollama.hardware_info()
    assert set(hw) == {"ram", "ram_frei", "vram", "platz"}

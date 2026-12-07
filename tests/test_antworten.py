import pytest

from kifix.backends import befehle_aus_antwort, parse_answer
from kifix.markdown import antwort_zu_html, chat_zu_html
from kifix.system import chat_als_markdown


def test_parse_answer_normales_json():
    erklaerung, befehle = parse_answer(
        '{"erklaerung": "Sperre", "befehle": [{"befehl": "pgrep pacman", "beschreibung": "prüfen", "riskant": false}]}')
    assert erklaerung == "Sperre"
    assert befehle == [{"befehl": "pgrep pacman", "beschreibung": "prüfen", "riskant": False}]


def test_parse_answer_mit_codezaun_und_vortext():
    text = 'Hier die Antwort:\n```json\n{"erklaerung": "x", "befehle": []}\n```'
    assert parse_answer(text) == ("x", [])


def test_parse_answer_markiert_riskante_befehle_selbst():
    _, befehle = parse_answer('{"erklaerung": "", "befehle": [{"befehl": "rm -rf /tmp/x", "riskant": false}]}')
    assert befehle[0]["riskant"] is True


def test_parse_answer_maximal_drei_befehle_und_leere_werden_ignoriert():
    items = ",".join(f'{{"befehl": "cmd{i}"}}' for i in range(6)) + ',{"befehl": "  "}, "kein dict"'
    _, befehle = parse_answer('{"erklaerung": "", "befehle": [' + items + "]}")
    assert [b["befehl"] for b in befehle] == ["cmd0", "cmd1", "cmd2"]


def test_parse_answer_ohne_json_wirft_fehler():
    with pytest.raises(ValueError):
        parse_answer("Das weiß ich leider nicht.")


def test_befehle_aus_antwort_nur_shell_codebloecke():
    antwort = (
        "Probiere:\n```bash\n# Kommentar\n$ ls -la\nsudo pacman -Syu\n```\n"
        "Ausgabe:\n```text\ntotal 0\n```\n"
        "Noch einer:\n```\nfind . -name '*.py'\n```\n"
    )
    assert befehle_aus_antwort(antwort) == ["ls -la", "sudo pacman -Syu", "find . -name '*.py'"]


def test_befehle_aus_antwort_zeilenfortsetzung_und_duplikate():
    antwort = "```sh\nrsync -av \\\n  quelle/ ziel/\nrsync -av quelle/ ziel/\n```"
    assert befehle_aus_antwort(antwort) == ["rsync -av quelle/ ziel/"]


def test_befehle_aus_antwort_hoechstens_fuenf():
    antwort = "```bash\n" + "\n".join(f"cmd{i}" for i in range(9)) + "\n```"
    assert len(befehle_aus_antwort(antwort)) == 5


def test_antwort_zu_html_maskiert_html_im_code():
    html = antwort_zu_html("Text mit <b>\n```bash\necho '<script>'\n```", "#eee")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "<pre" in html


def test_chat_zu_html_zeigt_beide_seiten():
    html = chat_zu_html([{"wer": "du", "text": "Frage?"}, {"wer": "ki", "text": "Antwort."}], dunkel=False)
    assert "Frage?" in html and "Antwort." in html


def test_chat_als_markdown():
    md = chat_als_markdown([{"wer": "du", "text": "Frage"}, {"wer": "ki", "text": "Antwort"},
                            {"wer": "info", "text": "Hinweis"}], titel="Test")
    assert md.startswith("# Test\n")
    assert "**Du:** Frage" in md and "**KI:**" in md and "_Hinweis_" in md

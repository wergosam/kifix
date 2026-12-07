from kifix.aktivitaet import SPINNER, dauer_text, punkte, spinner_zeichen


def test_spinner_dreht_sich_im_kreis():
    assert [spinner_zeichen(i) for i in range(len(SPINNER))] == list(SPINNER)
    assert spinner_zeichen(len(SPINNER)) == SPINNER[0]


def test_punkte_wechseln_langsam():
    assert [punkte(i) for i in (0, 2, 3, 5, 6, 8, 9)] == [".", ".", "..", "..", "...", "...", "."]


def test_dauer_text():
    assert dauer_text(0) == "0 s" and dauer_text(7.9) == "7 s" and dauer_text(59) == "59 s"
    assert dauer_text(125) == "2 min 05 s" and dauer_text(-3) == "0 s"

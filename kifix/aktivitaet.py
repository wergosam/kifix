"""Darstellung der Aktivitätsanzeige (Spinner, Punkte, Laufzeit) – frei von Qt, damit testbar."""

SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


def spinner_zeichen(frame):
    """Das Zeichen des Drehkreuzes zum laufenden Bild (100 ms pro Bild)."""
    return SPINNER[frame % len(SPINNER)]


def punkte(frame, takt=3):
    """».«, »..«, »...« im Wechsel; ``takt`` Bilder lang je Stufe."""
    return "." * (1 + (frame // takt) % 3)


def dauer_text(sekunden):
    """»7 s« bzw. »2 min 05 s«."""
    s = max(0, int(sekunden))
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60:02d} s"

"""Jeder Zweig der Texte und Verdikte mit Werten von Hand; die Elo-Rechnung an einfachen Fällen."""

import pytest

import nuf_evaluation as E

VOLL = E.C.UNENDLICH


def test_punkte_und_prozent():
    assert (E.punkte(0), E.punkte(41), E.punkte(-358)) == ("0,00", "+0,41", "-3,58")
    assert E.punkte(29999) == "Matt in 1"
    assert (E.prozent(120, 100), E.prozent(80, 100), E.prozent(100, 100), E.prozent(5, 0)) == ("+20 %", "−20 %", "±0 %", "±0 %")


@pytest.mark.parametrize("fenster, text", [
    ((-VOLL, VOLL), "Wie gut?"),
    ((41, 42), "besser als +0,41?"),
    ((41, VOLL), "über +0,41: wie gut?"),
    ((-VOLL, 80), "unter +0,80: wie gut?"),
    ((8, 88), "+0,08 bis +0,88?"),
])
def test_frage(fenster, text):
    assert E.frage_text(*fenster) == text


def test_antwort():
    assert E.antwort_text(41, 42, 30) == "nein, höchstens +0,30"
    assert E.antwort_text(41, 42, 55) == "ja, mindestens +0,55"
    assert E.antwort_text(41, VOLL, 30) == "höchstens +0,30"
    assert E.antwort_text(8, 88, 120) == "mindestens +1,20"
    assert E.antwort_text(8, 88, 60) == "genau +0,60"


def test_nachsuche_und_zaehlung():
    assert E.nachsuche_text([(3, 0, 1, 0)]) == "–"
    assert E.nachsuche_text([(3, 41, 42, 50), (3, 41, VOLL, 60)]) == "genau +0,60"
    zeilen = [
        {"versuche": [(3, -VOLL, VOLL, 41)]},
        {"versuche": [(3, 41, 42, 30)]},
        {"versuche": [(3, 41, 42, 41)]},                        # genau an der Grenze: nicht besser
        {"versuche": [(3, 41, 42, 50), (3, 41, VOLL, 60)]},
        {"versuche": [(3, 60, VOLL, 70)]},                       # volles Fenster, besser ohne zweite Frage
        {"versuche": []},                                        # gar nicht gefragt
    ]
    assert E.zaehle_fragen(zeilen) == {"spaeter": 4, "nein": 2, "einmal": 3, "nachgesucht": 1}


@pytest.mark.parametrize("verlauf, erwartet", [
    ([(1, "a", 0), (2, "a", 0), (3, "a", 100), (4, "a", 120)], (60, 140, "getroffen")),
    ([(1, "a", 0), (2, "a", 0), (3, "a", 100), (4, "a", 140)], (60, 140, "darueber")),
    ([(1, "a", 0), (2, "a", 0), (3, "a", 100), (4, "a", 60)], (60, 140, "darunter")),
    ([(1, "a", 0), (2, "a", 0), (3, "a", 29990), (4, "a", 29990)], None),     # Matt: kein Fenster
    ([(1, "a", 0), (2, "a", 0), (3, "a", 100)], None),                         # Tiefe 3: kein Fenster
])
def test_aspirationsfenster(verlauf, erwartet):
    assert E.asp_fenster(verlauf, True) == erwartet
    assert E.asp_fenster(verlauf, False) is None


def test_verdikt_beide_aus():
    art, text = E.verdikt(False, False, {}, 100, 100, 5, 5)
    assert art == "info" and "Beide Schalter sind aus" in text


def test_verdikt_nullfenster_spart():
    art, text = E.verdikt(True, False, {"spaeter": 45, "nein": 44, "einmal": 44, "nachgesucht": 1}, 200, 100, 48, 48)
    assert art == "success" and "waren 44 mit einer Frage erledigt" in text and "1 mussten" in text
    assert "Das Nullfenster spart hier: 100 statt 200 Knoten (−50 %)" in text and "derselbe" in text


def test_verdikt_nullfenster_kostet():
    art, text = E.verdikt(True, False, {"spaeter": 3, "nein": 1, "einmal": 1, "nachgesucht": 2}, 100, 150, 48, 48)
    assert art == "warning" and "kostet hier mehr: 150 statt 100 Knoten (+50 %)" in text


def test_verdikt_beide_und_aspiration():
    assert "Nullfenster und Aspirationsfenster zusammen sparen" in E.verdikt(True, True, {"spaeter": 0}, 100, 50, 1, 1)[1]
    assert "Das Aspirationsfenster kostet" in E.verdikt(False, True, {"spaeter": 0}, 100, 150, 1, 1)[1]
    art, text = E.verdikt(False, True, {"spaeter": 0}, 100, 100, 1, 1)
    assert art == "info" and "ändert sich nichts" in text
    assert "Achtung" in E.verdikt(True, False, {"spaeter": 0}, 100, 50, 1, 2)[1]


def test_bilanz_und_urteil():
    b = E.bilanz(["22", "11", "00", "21"])
    assert (b["partien"], b["siege"], b["remis"], b["niederlagen"]) == (8, 3, 3, 2)
    assert E.bilanz(["20", "02", "11"])["elo"] == pytest.approx(0)
    assert E.urteil({"von": 1, "bis": 9}) == "stärker" and E.urteil({"von": -9, "bis": -1}) == "schwächer"
    assert E.urteil({"von": -1, "bis": 9}) == "nicht nachweisbar"
    assert E.elo_text({"elo": -12.4, "von": -40, "bis": 15}) == "−12 Elo (−40 bis +15, nicht nachweisbar)"


def test_abstand():
    assert E.abstand([0, 0, 10, 60]) == {"schlechter": 2, "halber_bauer": 1, "mittel": 17.5}


def _zaehler(rfp_mit, nz_mit):
    seite = lambda r, n, k=1000: {"knoten": k, "rfp": r, "null_versuche": n, "erreichte_tiefe": 8.0}
    return [{"lauf": "Tiefe 9", "grenze": 0, "mit": seite(1, 1, 900), "ohne": seite(1, 1)},
            {"lauf": "50.000 Knoten", "grenze": 50000, "mit": seite(rfp_mit, nz_mit), "ohne": seite(100, 100)}]


def _duelle(np50, voll50):
    d = {k: {"paare": ["11"] * 200} for k in E.DUELLE_URSACHE}
    d["np_pvs_50"] = {"paare": np50}
    d["voll_pvs_50"] = {"paare": voll50}
    return d


def test_verdikt_ursache_nicht_belegt():
    gleich = ["20", "02"] * 100
    art, text = E.verdikt_ursache(_zaehler(103, 116), _duelle(gleich, gleich))
    assert art == "warning" and "stimmt nur zum Teil" in text and "1,03-mal so oft" in text and "1,16-mal so oft" in text
    assert "nicht belegt" in text and "bleibt eine Vermutung" in text
    assert "Bei Tiefe 9 braucht die volle Engine 900 statt 1.000 Knoten (−10 %)" in text and "bis Tiefe 8,00 statt 8,00" in text


def test_verdikt_ursache_belegt_und_andere_zaehlungen():
    art, text = E.verdikt_ursache(_zaehler(90, 80), _duelle(["22"] * 150 + ["11"] * 50, ["00"] * 150 + ["11"] * 50))
    assert art == "success" and "greifen öfter) stimmt nicht" in text and "ist gestützt" in text and "bleibt eine Vermutung" not in text
    art, text = E.verdikt_ursache(_zaehler(170, 160), _duelle(["11"] * 200, ["11"] * 200))
    assert "greifen öfter) stimmt:" in text and "1,70-mal so oft" in text

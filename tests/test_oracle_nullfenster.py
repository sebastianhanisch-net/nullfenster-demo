"""Orakel: Nullfenster und Aspirationsfenster ändern am Ergebnis nichts, und jede Antwort der Suche stimmt.

Zweiter Rechenweg in Python (schach_ref.py, unabhängig geschrieben): volles Minimax mit Ruhesuche bei Tiefe 1 bis 2, für Tiefe 3 und 4
eine Alpha-Beta-Suche in dieser Datei (ohne Nullfenster; bei kleiner Tiefe gegen das volle Minimax geprüft). Bewertung ist hier die
Materialzählung; die Fenster hängen nicht an der Bewertung, und für die volle Bewertung wird zusätzlich der Kern mit und ohne die
Fenster verglichen."""

import functools
import random

import pytest
import schachkern

import nuf_algorithm as A
import nuf_constants as C
import schach_ref as R

KERN = "qs,order,eval=mat"
VARIANTEN = ("", ",pvs", ",asp", ",pvs,asp")
KLEIN = ["bauer", "matt1", "gabel", "endspiel", "start"]     # hier ist das volle Aufzählen in Python bezahlbar


def alphabeta(st, tiefe, alpha=-R.MATT, beta=R.MATT, ply=0, verlauf=()):
    """Negamax mit Alpha-Beta und Ruhesuche am Rand, Regeln wie R.minimax (fail-hard außerhalb des Fensters)."""
    if ply > 0 and R._remis(st, verlauf):
        return 0
    if tiefe <= 0:
        return R.ruhesuche_begrenzt(st, alpha, beta, ply=ply)
    zuege = R.legale(st)
    if not zuege:
        return -R.MATT + ply if R.im_schach(st) else 0
    zuege.sort(key=lambda paar: -R.WERT[st.brett.get(paar[0][1], "p").lower()] if paar[0][1] in st.brett else 0)
    davor = verlauf + (st.schluessel(),)
    best = -R.MATT
    for _, neu in zuege:
        wert = -alphabeta(neu, tiefe - 1, -beta, -max(alpha, best), ply + 1, davor)
        best = max(best, wert)
        if best >= beta:
            break
    return best


@functools.cache
def wurzelwerte_ab(fen, tiefe):
    """{Zug: exakter Wert} für jeden ersten Zug (zwischengespeichert: mehrere Tests fragen dieselbe Stellung)."""
    st = R.Stellung.aus_fen(fen)
    davor = (st.schluessel(),)
    return {R.uci(z): -alphabeta(neu, tiefe - 1, ply=1, verlauf=davor) for z, neu in R.legale(st)}


@pytest.mark.parametrize("stellung", KLEIN)
@pytest.mark.parametrize("tiefe", [1, 2])
def test_die_alphabeta_referenz_rechnet_wie_das_volle_minimax(stellung, tiefe):
    fen = C.STELLUNGEN[stellung][1]
    assert wurzelwerte_ab(fen, tiefe) == R.wurzelwerte(R.Stellung.aus_fen(fen), tiefe, qs="begrenzt")


def _zufallsstellungen(anzahl=6, seed=11):
    zufall = random.Random(seed)
    out = []
    while len(out) < anzahl:
        fen = C.STELLUNGEN[zufall.choice(["bauer", "matt1", "gabel", "endspiel"])][1]
        for _ in range(zufall.randint(2, 14)):
            stand = schachkern.stand(fen)
            if stand["ende"]:
                break
            fen = schachkern.stand(fen, [zufall.choice(stand["legal"])])["fen"]
        if not schachkern.stand(fen)["ende"]:
            out.append(fen)
    return out


def _gleich_wie_referenz(fen, tiefe):
    werte = wurzelwerte_ab(fen, tiefe)
    best = max(werte.values())
    for zusatz in VARIANTEN:
        r = schachkern.suche(fen, KERN + zusatz, tiefe)
        assert r["wert"] == best, (fen, tiefe, zusatz)
        assert werte[r["zug"]] == best, (fen, tiefe, zusatz)


@pytest.mark.parametrize("stellung", KLEIN)
def test_wert_mit_und_ohne_fenster_bei_tiefe_1_und_2(stellung):
    for tiefe in (1, 2):
        _gleich_wie_referenz(C.STELLUNGEN[stellung][1], tiefe)


@pytest.mark.parametrize("stellung", ["bauer", "gabel", "endspiel"])
def test_wert_bei_tiefe_3(stellung):
    _gleich_wie_referenz(C.STELLUNGEN[stellung][1], 3)


@pytest.mark.parametrize("stellung", ["bauer", "gabel"])
def test_wert_bei_tiefe_4_mit_aspirationsfenster(stellung):
    _gleich_wie_referenz(C.STELLUNGEN[stellung][1], 4)


def test_wert_an_zufaelligen_stellungen():
    for fen in _zufallsstellungen():
        for tiefe in (1, 2, 3):
            _gleich_wie_referenz(fen, tiefe)


def _protokoll_pruefen(fen, tiefe, pvs, asp):
    """Jede Frage an der Wurzel: Fenster richtig gewählt, jede Antwort zum wahren Wert passend, Nachsuche genau dann, wenn nötig."""
    werte = wurzelwerte_ab(fen, tiefe)
    p = schachkern.protokoll(fen, KERN + (",pvs" if pvs else "") + (",asp" if asp else ""), tiefe, 0)
    zeilen = p["zeilen"]
    assert sorted(z["zug"] for z in zeilen) == sorted(werte), "jeder erste Zug steht genau einmal da"
    anfang_alpha, beta = zeilen[0]["versuche"][0][1:3]
    alpha = anfang_alpha
    for nr, z in enumerate(zeilen):
        wahr = werte[z["zug"]]
        for k, (_, a, b, w) in enumerate(z["versuche"]):
            assert a == alpha, (z["zug"], nr, "Alpha ist der bisher beste Wert")
            if pvs and nr > 0 and k == 0:
                assert b == a + 1, (z["zug"], "Nullfenster")
            else:
                assert b == beta, (z["zug"], "weites Fenster")
            if w <= a:
                assert wahr <= w, (z["zug"], "Schranke „höchstens“", wahr, w)
            elif w >= b:
                assert wahr >= w, (z["zug"], "Schranke „mindestens“", wahr, w)
            else:
                assert wahr == w, (z["zug"], "genauer Wert", wahr, w)
        erste = z["versuche"][0]
        if pvs and nr > 0:
            nachsuche = erste[1] < erste[3] < beta
            assert len(z["versuche"]) == (2 if nachsuche else 1), (z["zug"], erste)
        else:
            assert len(z["versuche"]) == 1
        alpha = max(alpha, z["versuche"][-1][3])
    assert p["wert"] == max(werte.values())


@pytest.mark.parametrize("stellung", KLEIN)
@pytest.mark.parametrize("pvs", [False, True])
def test_protokoll_bei_tiefe_2(stellung, pvs):
    _protokoll_pruefen(C.STELLUNGEN[stellung][1], 2, pvs, False)


@pytest.mark.parametrize("stellung", ["bauer", "gabel"])
@pytest.mark.parametrize("pvs, asp", [(False, False), (True, False), (False, True), (True, True)])
def test_protokoll_bei_tiefe_4(stellung, pvs, asp):
    _protokoll_pruefen(C.STELLUNGEN[stellung][1], 4, pvs, asp)


def test_fehlgeschlagenes_aspirationsfenster_heisst_wert_ausserhalb():
    fen = C.STELLUNGEN["gabel"][1]
    r = schachkern.suche(fen, KERN + ",asp", 4)
    vorher, wert = max(wurzelwerte_ab(fen, 3).values()), max(wurzelwerte_ab(fen, 4).values())
    assert r["verlauf"][-2][2] == vorher and r["verlauf"][-1][2] == wert
    ausserhalb = not vorher - C.ASP_HALB < wert < vorher + C.ASP_HALB
    assert (r["statistik"]["asp_fehl"] > 0) == ausserhalb


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_volle_bewertung_gleicher_wert_mit_und_ohne_fenster(stellung):
    """Kern gegen sich selbst mit der Bewertung der App (die Referenz oben kennt nur Material)."""
    fen = C.STELLUNGEN[stellung][1]
    tiefen = (1, 2, 3, 4)
    for tiefe in tiefen:
        werte = {(pvs, asp): A.suche(fen, tiefe, pvs, asp)["wert"] for pvs in (False, True) for asp in (False, True)}
        assert len(set(werte.values())) == 1, (stellung, tiefe, werte)
        exakt = max(w for _, w, _, _ in schachkern.wurzelzuege(fen, C.BASIS, tiefe))
        assert werte[(False, False)] == exakt, (stellung, tiefe)

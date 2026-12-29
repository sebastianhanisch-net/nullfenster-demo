"""Jede Zahl aus README, App und Preset-Hilfen wird hier geprüft. Die kleinen Messreihen werden neu gerechnet, von den teuren
(Tiefe 5, 50.000 Knoten je Zug, Partien) ein fester Teil; die gespeicherten Werte sind dort fest eingetragen und gegen die README
gehalten."""

from pathlib import Path

import pytest
import schachkern

import nuf_algorithm as A
import nuf_constants as C
import nuf_evaluation as E
from schach_brett import notation
from tools import messen

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _punkte(n):
    return f"{n:,}".replace(",", ".")


# ---------- Knoten ----------

# (Reihe, Tiefe): (volles Fenster, Nullfenster, Median, teurer in x Stellungen)
KNOTEN = {
    ("sortiert", 1): (9307, 10015, 0.90909, 176), ("sortiert", 2): (58638, 58935, 0.98835, 107), ("sortiert", 3): (370125, 356313, 1.00826, 92),
    ("sortiert", 4): (1938593, 1678851, 1.11182, 50), ("sortiert", 5): (11418177, 8989626, 1.19905, 29),
    ("unsortiert", 1): (10438, 11516, 0.90625, 189), ("unsortiert", 2): (105132, 81535, 1.18563, 40),
    ("unsortiert", 3): (1137725, 850912, 1.30067, 15), ("unsortiert", 4): (14660793, 7217163, 1.77655, 1),
    ("ohne_ruhesuche", 1): (5345, 5615, 0.96296, 120), ("ohne_ruhesuche", 2): (27299, 33830, 0.92453, 185),
    ("ohne_ruhesuche", 3): (259176, 270030, 0.93216, 140), ("ohne_ruhesuche", 4): (1302232, 1464885, 0.89561, 161),
}
NAMEN = {"sortiert": "ja", "unsortiert": "nein", "ohne_ruhesuche": "ja, ohne Ruhesuche"}


@pytest.fixture(scope="module")
def knoten():
    return E.lade("knoten.json")


def test_knoten_datei_passt_zu_den_festen_werten_und_zur_readme(knoten):
    assert knoten["stellungen"] == 200
    gefunden = {(r, z["tiefe"]): (z["ohne"], z["mit"], z["median"], z["mehr"]) for r in NAMEN for z in knoten[r]}
    assert gefunden == KNOTEN
    for (reihe, tiefe), (ohne, mit, median, mehr) in KNOTEN.items():
        zeile = f"| {NAMEN[reihe]} | {tiefe} | {_punkte(ohne)} | {_punkte(mit)} | {E.komma(median, 2)} | {mehr} |"
        assert zeile in README, zeile
    for reihe in ("sortiert", "unsortiert", "ohne_ruhesuche", "tabelle"):     # gleicher Wert in jeder Stellung
        assert all(z["gleich"] == 200 for z in knoten[reihe]), reihe


@pytest.mark.parametrize("reihe, einstellung, tiefen", [
    ("sortiert", C.SORTIERT, (1, 2, 3, 4)), ("unsortiert", C.UNSORTIERT, (1, 2, 3)), ("ohne_ruhesuche", C.OHNE_RUHE, (1, 2, 3, 4)),
    ("tabelle", "qs,order,tt,eval=full", (1, 2, 3, 4)),
])
def test_knoten_neu_gerechnet(knoten, reihe, einstellung, tiefen):
    fens = messen.stellungen()
    for t in tiefen:
        assert messen.knoten_zeile(fens, einstellung, t) == knoten[reihe][t - 1], (reihe, t)


def test_aspiration_neu_gerechnet_bei_tiefe_4(knoten):
    assert messen.asp_zeile(messen.stellungen(), 4) == knoten["aspiration"][0]


def test_aspiration_zahlen_und_readme(knoten):
    werte = [(z["tiefe"], z["ohne"], z["asp"], z["beide"], z["asp_fehl"], z["beide_fehl"]) for z in knoten["aspiration"]]
    assert werte == [(4, 1938593, 1611337, 1641663, 1, 1), (5, 11418177, 8464292, 8736975, 2, 2)]
    for t, ohne, asp, beide, fehl, _ in werte:
        assert f"| {t} | {_punkte(ohne)} | {_punkte(asp)} | {_punkte(beide)} | {fehl} |" in README
    assert all(z["asp_gleich"] == 200 and z["beide_gleich"] == 200 for z in knoten["aspiration"])


def test_ruhesuche_anteil_und_tabelle(knoten):
    z = knoten["sortiert"][4]
    assert (z["ohne_ruhe"], z["mit_ruhe"], z["ohne"] - z["ohne_ruhe"], z["mit"] - z["mit_ruhe"]) == (10444735, 8041096, 973442, 948530)
    for n in (10444735, 8041096, 973442, 948530):
        assert _punkte(n) in README
    assert E.prozent(8041096, 10444735) == "−23 %" and E.prozent(948530, 973442) == "−3 %"
    assert "−23 %" in README and "−3 %" in README
    mit_tt = knoten["tabelle"][4]
    # Median 1,07541, gerundet auf zwei Stellen 1,08
    assert mit_tt["median"] == 1.07541 and "Faktor im Median 1,08" in README
    assert E.komma(knoten["sortiert"][3]["median"], 2) == "1,11"


def test_nachsuchen_ohne_sortierung_sind_haeufiger(knoten):
    gut, schlecht = knoten["sortiert"][3], knoten["unsortiert"][3]
    assert (gut["nachsuchen"], schlecht["nachsuchen"]) == (5553, 22563)
    art, text = E.verdikt_knoten(knoten)
    assert art == "info" and "1,20-mal" in text and "1,78-mal gegenüber 1,11-mal" in text and "22.563 statt 5.553" in text
    assert "−23 %" in E.verdikt_ruhe(knoten)[1]


def test_gleichstand_der_wurzelzuege_in_der_readme(knoten):
    assert [z["gleicher_zug"] for z in knoten["sortiert"]] == [200, 200, 200, 199, 198]


# ---------- Zähler der vollen Engine ----------

# Lauf -> (Knoten mit, Knoten ohne, erreichte Tiefe mit, ohne, „weit drüber“ Faktor, Null-Zug Faktor)
ZAEHLER = {
    "Tiefe 7": (2793166, 2842547, 7.0, 7.0, "1,03", "1,19"),
    "Tiefe 9": (12993470, 13579429, 9.0, 9.0, "1,03", "1,16"),
    "8.000 Knoten": (1600335, 1600267, 6.0, 5.965, "1,01", "1,16"),
    "50.000 Knoten": (10000363, 10000310, 8.305, 8.29, "1,04", "1,16"),
}


@pytest.fixture(scope="module")
def zaehler():
    return E.lade("zaehler.json")


def test_zaehler_zahlen_und_readme(zaehler):
    assert [(z["lauf"], z["tiefe"], z["grenze"]) for z in zaehler] == [tuple(lauf) for lauf in C.ZAEHL_LAEUFE]
    for z in zaehler:
        mit, ohne, t_mit, t_ohne, weit, null = ZAEHLER[z["lauf"]]
        assert (z["mit"]["knoten"], z["ohne"]["knoten"], z["mit"]["erreichte_tiefe"], z["ohne"]["erreichte_tiefe"]) == (mit, ohne, t_mit, t_ohne)
        assert (E.komma(E.haeufigkeit(z, "rfp"), 2), E.komma(E.haeufigkeit(z, "null_versuche"), 2)) == (weit, null)
        tab = E.zaehler_tabelle([z])
        zeile = (f"| {z['lauf']} | {_punkte(ohne)} / {_punkte(mit)} | {tab[0]['Tiefe']} / {tab[1]['Tiefe']} | "
                 f"{tab[0]['weit drüber']} / {tab[1]['weit drüber']} | {tab[0]['Null-Zug']} / {tab[1]['Null-Zug']} |")
        assert zeile in README, zeile


@pytest.mark.parametrize("nummer", [0, 2])
def test_zaehler_neu_gerechnet(zaehler, nummer):
    assert messen.zaehler([C.ZAEHL_LAEUFE[nummer]]) == [zaehler[nummer]]


# ---------- Abstand zur Suche ohne Kürzen ----------


def test_referenz_zahlen_und_readme():
    r = E.lade("referenz.json")
    assert (r["tiefe"], r["stellungen"], len(r["mit"]), len(r["ohne"])) == (C.REFERENZ_TIEFE, 200, 200, 200)
    mit, ohne = E.abstand(r["mit"]), E.abstand(r["ohne"])
    assert (mit["schlechter"], ohne["schlechter"], mit["halber_bauer"], ohne["halber_bauer"]) == (88, 93, 0, 0)
    assert (E.komma(mit["mittel"] / 100, 2), E.komma(ohne["mittel"] / 100, 2)) == ("0,05", "0,06")
    assert "88" in README and "93" in README and "0,05" in README and "0,06" in README


def test_referenz_neu_gerechnet_an_den_ersten_stellungen():
    gespeichert, neu = E.lade("referenz.json"), messen.referenz(12)
    assert neu["mit"] == gespeichert["mit"][:12] and neu["ohne"] == gespeichert["ohne"][:12]


# ---------- Presets und Texte der App ----------


def _lauf(name):
    p = C.PRESETS[name]
    fen = C.STELLUNGEN[p["stellung"]][1]
    return fen, p["tiefe"], A.suche(fen, p["tiefe"], False, False), A.suche(fen, p["tiefe"], p["pvs"], p["asp"])


def test_preset_mittelspiel_halbe_knoten():
    _, _, voll, mit = _lauf("Ruhiges Mittelspiel (Voreinstellung)")
    assert (voll["knoten"], mit["knoten"], voll["wert"]) == (78357, 39058, mit["wert"])


def test_preset_erster_zug_schlecht_sechs_nachsuchen():
    fen, tiefe, voll, mit = _lauf("Erster Zug schlecht: Nachsuchen")
    zeilen = A.protokoll(fen, tiefe, True, False)["zeilen"]
    assert E.zaehle_fragen(zeilen)["nachgesucht"] == 6 and (voll["knoten"], mit["knoten"]) == (218, 322)
    assert zeilen[0]["versuche"][0][3] == -358 and E.zaehle_fragen(zeilen)["spaeter"] == 22
    antworten = {notation(fen, z["zug"]): [v[3] for v in z["versuche"]] for z in zeilen}
    assert (antworten["Db2×c3"], antworten["Kg1–f1"], antworten["Db2–a1"]) == ([-358], [-651], [279, 279])
    for text in ("Db2×c3 ist −3,58", "höchstens −6,51", "mindestens +2,79", "genau\n+2,79", "sechs nachgesucht", "322 statt 218"):
        assert " ".join(text.split()) in " ".join(README.split()), text


def test_preset_nullfenster_kostet_mehr():
    _, _, voll, mit = _lauf("Nullfenster kostet hier mehr")
    assert (voll["knoten"], mit["knoten"]) == (40966, 48299)


def test_preset_aspiration_trifft_und_verfehlt():
    _, _, voll, mit = _lauf("Aspirationsfenster trifft")
    assert E.asp_fenster(mit["verlauf"], True)[2] == "getroffen" and (voll["knoten"], mit["knoten"]) == (78357, 42644)
    _, _, voll, mit = _lauf("Aspirationsfenster verfehlt")
    assert E.asp_fenster(mit["verlauf"], True)[2] != "getroffen" and mit["statistik"]["asp_fehl"] == 1
    assert (voll["knoten"], mit["knoten"]) == (2388, 4174)


def test_texte_nennen_die_werte_des_kerns():
    """Die Fensterbreite „±0,4 Bauern“ und „ab Tiefe 4“ aus der App stimmen mit dem, was der Kern tut."""
    assert (C.ASP_HALB, C.ASP_AB) == (40, 4)
    fen = C.STELLUNGEN["mittelspiel"][1]
    alpha, beta = A.protokoll(fen, 4, False, True)["zeilen"][0]["versuche"][0][1:3]
    vorher = A.suche(fen, 3, False, False)["wert"]
    assert (alpha, beta) == (vorher - 40, vorher + 40)
    a3, b3 = A.protokoll(fen, 3, False, True)["zeilen"][0]["versuche"][0][1:3]
    assert (a3, b3) == (-C.UNENDLICH, C.UNENDLICH)
    for text in ((ROOT / "app.py").read_text(encoding="utf-8"), README):
        assert "0,4 Bauern" in text and "Tiefe 4" in text


def test_grenzen_der_app_sind_durch_die_messung_gedeckt():
    knoten = E.lade("knoten.json")
    assert all(z["mehr"] > knoten["stellungen"] / 2 for z in knoten["sortiert"][:2])           # „Flache Suche“
    assert all(z["median"] < 1 for z in knoten["ohne_ruhesuche"])                               # „Ohne Ruhesuche“
    assert E.bilanz({d["kurz"]: d for d in E.lade("partien.json")}["voll_pvs_50"]["paare"])["bis"] < 0    # „Volle Engine“


# ---------- Partien ----------

# Kurzname -> (Siege, Remis, Niederlagen, Elo, von, bis) aus Sicht der Engine mit der Technik
PARTIEN = {
    "stand_pvs_8": (166, 64, 170, -3, -31, 24),
    "stand_asp_8": (166, 74, 160, 5, -17, 27),
    "voll_pvs_8": (139, 99, 162, -20, -49, 9),
    "voll_asp_8": (187, 89, 124, 55, 27, 85),
    "np_pvs_8": (136, 116, 148, -10, -37, 16),
    "npl_pvs_8": (165, 68, 167, -2, -23, 20),
    "voll_pvs_50": (106, 152, 142, -31, -57, -6),
    "np_pvs_50": (137, 123, 140, -3, -29, 24),
}
BEZEICHNUNG = {
    "stand_pvs_8": "Stand, Nullfenster", "stand_asp_8": "Stand, Aspiration", "voll_pvs_8": "Voll, Nullfenster", "voll_asp_8": "Voll, Aspiration",
    "voll_pvs_50": "Voll, Nullfenster", "np_pvs_8": "Voll ohne Null-Zug und Beschneiden, Nullfenster",
    "npl_pvs_8": "Voll ohne Null-Zug, Beschneiden und Kürzen, Nullfenster", "np_pvs_50": "Voll ohne Null-Zug und Beschneiden, Nullfenster",
}


@pytest.fixture(scope="module")
def duelle():
    return {d["kurz"]: d for d in E.lade("partien.json")}


def test_partien_passen_zu_den_einstellungen(duelle):
    assert [{k: d[k] for k in ("kurz", "engine", "technik", "a", "b", "knoten")} for d in duelle.values()] == list(C.DUELLE)
    assert all(len(d["paare"]) == 200 for d in duelle.values())
    for d in duelle.values():      # a mit, b ohne die Technik, sonst gleich
        assert d["technik"] in d["a"].split(",") and d["b"] == ",".join(w for w in d["a"].split(",") if w != d["technik"])


def test_partien_zahlen_und_readme(duelle):
    for kurz, d in duelle.items():
        b = E.bilanz(d["paare"])
        assert (b["siege"], b["remis"], b["niederlagen"], round(b["elo"]), round(b["von"]), round(b["bis"])) == PARTIEN[kurz], kurz
        tab = E.partien_tabelle(duelle, (kurz,))[0]
        zeile = f"| {BEZEICHNUNG[kurz]} | {tab['Knoten']} | {tab['S / R / N']} | {tab['Elo']} ({tab['95-%-Bereich']}) |"
        assert zeile in README, zeile


@pytest.mark.parametrize("duell", C.DUELLE, ids=[d["kurz"] for d in C.DUELLE])
def test_ein_teil_der_partien_liefert_beim_neuen_spielen_dasselbe(duelle, duell):
    anzahl = 1 if duell["knoten"] > 10000 else 2
    assert messen.partien(duell, messen.zugfolgen()[:anzahl], 2) == duelle[duell["kurz"]]["paare"][:anzahl]

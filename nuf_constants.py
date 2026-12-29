"""Stellungen, Regler-Grenzen, Presets und Mess-Einstellungen der Demo „Nullfenster“."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Die Engine der App: Ruhesuche, Zugsortierung, Bewertung von Hand. Ohne Tabelle und ohne Beschneiden, damit sich durch die
# Fenster am Ergebnis nichts ändert (nur an der Zahl der Knoten).
BASIS = "qs,order,eval=full"

# Schlüssel -> (Anzeigename, FEN)
STELLUNGEN = {
    "mittelspiel": ("Ruhiges Mittelspiel", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"),
    "gabel": ("Bauer mit Gabel dahinter", "6k1/5pp1/7p/8/3n4/2p5/1Q3PPP/6K1 w - - 0 1"),
    "eroeffnung": ("Abtausch in der Eröffnung", "r2qkb1r/ppp2ppp/2n2n2/3pp1B1/2B1P1b1/3P1N2/PPP2PPP/RN1QK2R w KQkq - 0 1"),
    "bauer": ("Gedeckter Bauer", "4k3/8/2p5/3p4/8/8/3Q4/4K3 w - - 0 1"),
    "matt1": ("Matt in 1", "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"),
    "start": ("Startstellung", START),
    "kiwipete": ("Volles Mittelspiel („Kiwipete“)", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"),
    "endspiel": ("Turmendspiel mit Bauern", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"),
}

TIEFE_MIN, TIEFE_MAX, TIEFE_STANDARD = 1, 5, 4
ASP_AB = 4            # ab dieser Tiefe wirkt das Aspirationsfenster (wie im Rechenkern)
ASP_HALB = 40         # halbe Breite des Aspirationsfensters in Hundertsteln eines Bauern (wie im Rechenkern)
UNENDLICH = 32000     # „kein Rand“ des Suchfensters (wie im Rechenkern)

# ---------- Messreihen ----------

MESS_TIEFEN = (1, 2, 3, 4, 5)
UNSORTIERT_BIS = 4    # ohne Zugsortierung wird die Suche sehr teuer
SORTIERT = "qs,order,eval=full"
UNSORTIERT = "qs,eval=full"
OHNE_RUHE = "order,eval=full"     # dieselbe Engine ohne Ruhesuche (Gegenprobe)

# Stand der Reihe vor diesem Stück (Ruhesuche, Zugsortierung, Tabelle, Bewertung) und die volle Engine mit allen Techniken der Reihe.
STAND = "qs,order,tt,eval=full,ttbits=16"
VOLL = "qs,order,tt,pvs,asp,nmp,lmr,chk,prune,see,eval=full,ttbits=16"
OHNE_NP = "qs,order,tt,pvs,asp,lmr,chk,see,eval=full,ttbits=16"             # volle Engine ohne Null-Zug und ohne Beschneiden
OHNE_NPL = "qs,order,tt,pvs,asp,chk,see,eval=full,ttbits=16"                # zusätzlich ohne das Kürzen später Züge
REFERENZ = "qs,order,see,chk,eval=full"     # dieselbe Engine ohne jedes Kürzen und Weglassen (Vergleichswert bei fester Tiefe)
REFERENZ_TIEFE = 5


def _ohne(einstellung: str, wort: str) -> str:
    return ",".join(w for w in einstellung.split(",") if w != wort)


def duell(kurz, engine, technik, a, knoten):
    """`a` ist die Engine mit der Technik `technik` ("pvs" oder "asp"), `b` dieselbe Engine ohne sie."""
    return {"kurz": kurz, "engine": engine, "technik": technik, "a": a, "b": _ohne(a, technik), "knoten": knoten}


# Reihenfolge = Reihenfolge, in der tools/messen.py spielt (die langen Läufe zuletzt).
DUELLE = (
    duell("stand_pvs_8", "Stand der Reihe", "pvs", STAND + ",pvs", 8000),
    duell("stand_asp_8", "Stand der Reihe", "asp", STAND + ",asp", 8000),
    duell("voll_pvs_8", "Volle Engine", "pvs", VOLL, 8000),
    duell("voll_asp_8", "Volle Engine", "asp", VOLL, 8000),
    duell("np_pvs_8", "ohne Null-Zug und Beschneiden", "pvs", OHNE_NP, 8000),
    duell("npl_pvs_8", "ohne Null-Zug, Beschneiden, Kürzen", "pvs", OHNE_NPL, 8000),
    duell("voll_pvs_50", "Volle Engine", "pvs", VOLL, 50000),
    duell("np_pvs_50", "ohne Null-Zug und Beschneiden", "pvs", OHNE_NP, 50000),
)

# Zähler der Suche, mit und ohne Nullfenster in der vollen Engine: (Kurzname, Suchtiefe, Knoten je Zug; 0 = keine Grenze)
ZAEHL_LAEUFE = (("Tiefe 7", 7, 0), ("Tiefe 9", 9, 0), ("8.000 Knoten", 64, 8000), ("50.000 Knoten", 64, 50000))
ZAEHLER = ("rfp", "null_versuche", "null_schnitte", "fut", "lmp", "lmr_gekuerzt", "pvs_nach")

PRESETS = {
    "Ruhiges Mittelspiel (Voreinstellung)": {"stellung": "mittelspiel", "tiefe": 4, "pvs": True, "asp": False},
    "Erster Zug schlecht: Nachsuchen": {"stellung": "gabel", "tiefe": 2, "pvs": True, "asp": False},
    "Nullfenster kostet hier mehr": {"stellung": "eroeffnung", "tiefe": 4, "pvs": True, "asp": False},
    "Aspirationsfenster trifft": {"stellung": "mittelspiel", "tiefe": 4, "pvs": False, "asp": True},
    "Aspirationsfenster verfehlt": {"stellung": "gabel", "tiefe": 4, "pvs": False, "asp": True},
}
PRESET_HELP = {
    "Ruhiges Mittelspiel (Voreinstellung)": "Mit Nullfenster braucht die Suche hier halb so viele Knoten.",
    "Erster Zug schlecht: Nachsuchen": "Der erste Zug ist schlecht, deshalb werden sechs spätere Züge nachgesucht: mehr Knoten als ohne.",
    "Nullfenster kostet hier mehr": "Ein Fall, in dem das Nullfenster mehr Knoten braucht.",
    "Aspirationsfenster trifft": "Der Wert liegt im geschätzten Fenster: etwas mehr als halb so viele Knoten.",
    "Aspirationsfenster verfehlt": "Der Wert liegt außerhalb des Fensters, die Tiefe wird neu gesucht: mehr Knoten.",
}

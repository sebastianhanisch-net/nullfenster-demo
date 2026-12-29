"""Texte zu Fenstern und Antworten, Kennzahlen und Verdikte (reine Funktionen) sowie das Lesen der Messreihen."""

from __future__ import annotations

import json
import math
from pathlib import Path

import nuf_constants as C
from schach_wert import ist_matt, wert_text, zahl

MESSUNG = Path(__file__).resolve().parent / "messung"


def lade(name: str):
    return json.loads((MESSUNG / name).read_text(encoding="utf-8"))


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(neu: int, alt: int) -> str:
    """Änderung gegenüber `alt` in Prozent mit Vorzeichen, z. B. "−12 %" oder "+48 %"."""
    p = round(100 * (neu - alt) / alt) if alt else 0
    return f"{'+' if p > 0 else '−' if p < 0 else '±'}{abs(p)} %"


# ---------- Fenster und Antworten ----------


def punkte(wert: int) -> str:
    """Wert in Bauern mit zwei Nachkommastellen (die Fenster sind oft nur 0,01 breit)."""
    if ist_matt(wert):
        return wert_text(wert)
    if wert == 0:
        return "0,00"
    return f"{wert / 100:+.2f}".replace(".", ",")


def frage_text(alpha: int, beta: int) -> str:
    """Was die Suche mit dem Fenster (alpha, beta) wissen will, in Bauern."""
    unten, oben = alpha <= -C.UNENDLICH, beta >= C.UNENDLICH
    if unten and oben:
        return "Wie gut?"
    if beta - alpha == 1:
        return f"besser als {punkte(alpha)}?"
    if oben:
        return f"über {punkte(alpha)}: wie gut?"
    if unten:
        return f"unter {punkte(beta)}: wie gut?"
    return f"{punkte(alpha)} bis {punkte(beta)}?"


def antwort_text(alpha: int, beta: int, wert: int) -> str:
    """Die Antwort: eine Schranke (höchstens, mindestens) oder der genaue Wert."""
    if beta - alpha == 1:
        return f"nein, höchstens {punkte(wert)}" if wert <= alpha else f"ja, mindestens {punkte(wert)}"
    if wert <= alpha:
        return f"höchstens {punkte(wert)}"
    if wert >= beta:
        return f"mindestens {punkte(wert)}"
    return f"genau {punkte(wert)}"


def nachsuche_text(versuche: list[tuple]) -> str:
    if len(versuche) < 2:
        return "–"
    return "; ".join(antwort_text(a, b, w) for _, a, b, w in versuche[1:])


def zaehle_fragen(zeilen: list[dict]) -> dict:
    """Züge nach dem ersten: wie viele mit einer Frage erledigt, wie viele nachgesucht."""
    spaeter = [z for z in zeilen[1:] if z["versuche"]]
    einmal = [z for z in spaeter if len(z["versuche"]) == 1]
    nein = [z for z in einmal if z["versuche"][0][3] <= z["versuche"][0][1]]
    return {"spaeter": len(spaeter), "nein": len(nein), "einmal": len(einmal), "nachgesucht": len(spaeter) - len(einmal)}


def asp_fenster(verlauf: list[tuple], asp: bool) -> tuple[int, int, str] | None:
    """(unten, oben, Ausgang) des Aspirationsfensters in der letzten Tiefe; None, wenn keines benutzt wurde.

    Der Kern nimmt ab Tiefe 4 den Wert der vorigen Tiefe ±0,4 Bauern (nicht bei Mattwerten). Ohne Tabelle ist der Endwert genau,
    deshalb zeigt er, ob der erste Versuch gepasst hat: Liegt er außerhalb, wurde die Tiefe mit vollem Fenster neu gesucht."""
    if not asp or not verlauf:
        return None
    tiefe = verlauf[-1][0]
    if tiefe < C.ASP_AB:
        return None
    vorher = verlauf[-2][2]
    if ist_matt(vorher):
        return None
    unten, oben = vorher - C.ASP_HALB, vorher + C.ASP_HALB
    wert = verlauf[-1][2]
    return unten, oben, "darunter" if wert <= unten else "darueber" if wert >= oben else "getroffen"


# ---------- Verdikt zur Stellung ----------


def verdikt(pvs: bool, asp: bool, fragen: dict, knoten_voll: int, knoten: int, wert_voll: int, wert: int) -> tuple[str, str]:
    """(Art, Text) zur Kernfrage „Warum reicht oft die Frage ‚besser als das Beste bisher?‘“.

    `knoten_voll`/`wert_voll`: Alpha-Beta mit vollem Fenster; `knoten`/`wert`: mit den gewählten Fenstern."""
    if not pvs and not asp:
        return "info", ("Beide Schalter sind aus: Das ist Alpha-Beta mit vollem Fenster. Jeder spätere Zug wird mit dem Rest des Fensters gefragt, "
                        "also auch danach, wie gut er ist, wenn er besser ist. Schalten Sie das Nullfenster ein.")
    gleich = "Der Wert ist derselbe wie mit vollem Fenster" if wert == wert_voll else (
        f"Achtung: Der Wert weicht ab ({punkte(wert)} statt {punkte(wert_voll)})")
    bilanz = f"{zahl(knoten)} statt {zahl(knoten_voll)} Knoten ({prozent(knoten, knoten_voll)})"
    art = "success" if knoten < knoten_voll else "warning" if knoten > knoten_voll else "info"
    teile = []
    if pvs:
        if fragen["spaeter"]:
            teile.append(f"Von {fragen['spaeter']} späteren Zügen an der Wurzel waren {fragen['nein']} mit einer Frage erledigt (nicht besser als "
                         f"das Beste bisher), {fragen['nachgesucht']} mussten nachgesucht werden.")
        else:
            teile.append("An der Wurzel gibt es hier nur einen Zug: Es gibt nichts zu fragen.")
    schalter = "Nullfenster und Aspirationsfenster zusammen" if pvs and asp else "Das Nullfenster" if pvs else "Das Aspirationsfenster"
    if knoten < knoten_voll:
        teile.append(f"{schalter} sparen hier: {bilanz}." if pvs and asp else f"{schalter} spart hier: {bilanz}.")
    elif knoten > knoten_voll:
        teile.append(f"{schalter} kosten hier mehr: {bilanz}." if pvs and asp else f"{schalter} kostet hier mehr: {bilanz}.")
    else:
        teile.append(f"An der Zahl der Knoten ändert sich nichts: {bilanz}.")
    teile.append(f"{gleich} ({punkte(wert)}).")
    return art, " ".join(teile)


# ---------- Messreihen ----------


def verdikt_knoten(daten: dict) -> tuple[str, str]:
    gut, schlecht = daten["sortiert"][-1], daten["unsortiert"][-1]
    g4 = daten["sortiert"][schlecht["tiefe"] - 1]
    return "info", (f"Bei guter Sortierung und Tiefe {gut['tiefe']} braucht Alpha-Beta im Median {komma(gut['median'], 2)}-mal so viele Knoten wie mit "
                    f"Nullfenster. Ohne Sortierung ist die Ersparnis bei Tiefe {schlecht['tiefe']} nicht kleiner, sondern größer: im Median "
                    f"{komma(schlecht['median'], 2)}-mal gegenüber {komma(g4['median'], 2)}-mal. Dabei wird auch häufiger nachgesucht "
                    f"({zahl(schlecht['nachsuchen'])} statt {zahl(g4['nachsuchen'])} Nachsuchen), bei entsprechend mehr Knoten.")


def bilanz(paare: list[str]) -> dict:
    """Siege, Remis, Niederlagen und Elo-Unterschied aus Sicht der ersten Einstellung. Jedes Paar sind zwei Partien derselben Eröffnung mit
    getauschten Farben, je in halben Punkten; der Fehlerbereich (95 %) rechnet mit dem Mittel je Paar."""
    ergebnisse = [(int(p[0]), int(p[1])) for p in paare]
    alle = [x for p in ergebnisse for x in p]
    mittel = [(a + b) / 4 for a, b in ergebnisse]
    n = len(mittel)
    m = sum(mittel) / n
    se = math.sqrt(sum((x - m) ** 2 for x in mittel) / (n - 1) / n)

    def elo(s: float) -> float:
        return -400 * math.log10(1 / min(0.999, max(0.001, s)) - 1)

    return {
        "partien": len(alle), "siege": alle.count(2), "remis": alle.count(1), "niederlagen": alle.count(0),
        "elo": elo(m), "von": elo(m - 1.96 * se), "bis": elo(m + 1.96 * se),
    }


def urteil(b: dict) -> str:
    """Kurzurteil zum Fehlerbereich."""
    if b["von"] > 0:
        return "stärker"
    if b["bis"] < 0:
        return "schwächer"
    return "nicht nachweisbar"


def elo_text(b: dict) -> str:
    """"+12 Elo (−3 bis +23, nicht nachweisbar)" mit dem Urteil zum 95-%-Bereich."""
    return f"{_vz(b['elo'])} Elo ({_vz(b['von'])} bis {_vz(b['bis'])}, {urteil(b)})"


def _vz(x: float) -> str:
    n = round(x)
    return f"+{n}" if n > 0 else f"−{-n}" if n < 0 else "0"


DUELLE_SPIEL = ("stand_pvs_8", "stand_asp_8", "voll_pvs_8", "voll_asp_8", "voll_pvs_50")
DUELLE_URSACHE = ("voll_pvs_8", "np_pvs_8", "npl_pvs_8", "voll_pvs_50", "np_pvs_50")
ENGINE_KURZ = {
    "stand_pvs_8": "Stand", "stand_asp_8": "Stand", "voll_pvs_8": "voll", "voll_asp_8": "voll", "voll_pvs_50": "voll",
    "np_pvs_8": "ohne Null-Zug, ohne Beschneiden", "npl_pvs_8": "zusätzlich ohne Kürzen", "np_pvs_50": "ohne Null-Zug, ohne Beschneiden",
}
TECHNIK = {"pvs": "Nullfenster", "asp": "Aspiration"}


def partien_tabelle(duelle: dict, auswahl: tuple) -> list[dict]:
    out = []
    for kurz in auswahl:
        d = duelle[kurz]
        b = bilanz(d["paare"])
        out.append({"Engine": ENGINE_KURZ[kurz], "Technik": TECHNIK[d["technik"]], "Knoten": zahl(d["knoten"]), "Elo": _vz(b["elo"]),
                    "95-%-Bereich": f"{_vz(b['von'])} bis {_vz(b['bis'])}", "S / R / N": f"{b['siege']} / {b['remis']} / {b['niederlagen']}"})
    return out


def verdikt_partien(duelle: dict) -> tuple[str, str]:
    b = {k: bilanz(duelle[k]["paare"]) for k in DUELLE_SPIEL}
    return "info", (f"Nullfenster: im Stand der Reihe bei 8.000 Knoten {elo_text(b['stand_pvs_8'])}; in der vollen Engine {elo_text(b['voll_pvs_8'])} bei 8.000 und "
                    f"{elo_text(b['voll_pvs_50'])} bei 50.000 Knoten. Aspirationsfenster (8.000 Knoten): im Stand {elo_text(b['stand_asp_8'])}, in der "
                    f"vollen Engine {elo_text(b['voll_asp_8'])}.")


def verdikt_ruhe(daten: dict) -> tuple[str, str]:
    z = daten["sortiert"][-1]
    haupt_ohne, haupt_mit = z["ohne"] - z["ohne_ruhe"], z["mit"] - z["mit_ruhe"]
    return "info", (f"Wo die Ersparnis herkommt (sortiert, Tiefe {z['tiefe']}): In der Ruhesuche sind es {zahl(z['mit_ruhe'])} statt "
                    f"{zahl(z['ohne_ruhe'])} Knoten ({prozent(z['mit_ruhe'], z['ohne_ruhe'])}), in der Hauptsuche {zahl(haupt_mit)} statt "
                    f"{zahl(haupt_ohne)} ({prozent(haupt_mit, haupt_ohne)}). Die Ersparnis liegt also fast ganz dort, wo Schlagzüge zu Ende "
                    "gerechnet werden.")


# ---------- Ursache in der vollen Engine ----------


def je_tausend(zaehler: int, knoten: int) -> float:
    return 1000 * zaehler / knoten


def zaehler_tabelle(zaehler: list[dict]) -> list[dict]:
    out = []
    for z in zaehler:
        for seite, name in (("ohne", "Voll"), ("mit", "Null")):
            w = z[seite]
            out.append({"Lauf": z["lauf"], "Fenster": name, "Mio. Knoten": komma(w["knoten"] / 1e6, 2), "Tiefe": komma(w["erreichte_tiefe"], 2),
                        "weit drüber": komma(je_tausend(w["rfp"], w["knoten"])), "Null-Zug": komma(je_tausend(w["null_versuche"], w["knoten"]))})
    return out


def haeufigkeit(zeile: dict, zaehler: str) -> float:
    """Wie viel öfter je Knoten mit Nullfenster als ohne (Faktor)."""
    return je_tausend(zeile["mit"][zaehler], zeile["mit"]["knoten"]) / je_tausend(zeile["ohne"][zaehler], zeile["ohne"]["knoten"])


def abstand(verlust: list[int]) -> dict:
    """Aus dem Abstand je Stellung (Hundertstel Bauern): wie oft schlechter, wie oft um mindestens einen halben Bauern, Mittel."""
    return {"schlechter": sum(v > 0 for v in verlust), "halber_bauer": sum(v >= 50 for v in verlust), "mittel": sum(verlust) / len(verlust)}


def verdikt_ursache(zaehler: list[dict], duelle: dict) -> tuple[str, str]:
    """Was die Messung zur Vermutung sagt. Der erste Teil (greifen die Abkürzungen öfter?) folgt aus den Zählern, der zweite (liegt
    der Verlust daran?) aus den Partien ohne Null-Zug und Beschneiden; er wird nur behauptet, wenn die Fehlerbereiche es tragen."""
    z = zaehler[-1]
    rfp, nz = haeufigkeit(z, "rfp"), haeufigkeit(z, "null_versuche")
    urteil_eins = "stimmt" if min(rfp, nz) >= 1.2 else "stimmt nur zum Teil" if max(rfp, nz) >= 1.1 else "stimmt nicht"
    teil1 = (f"Teil eins der Vermutung (die Abkürzungen greifen öfter) {urteil_eins}: Bei {z['lauf']} je Zug greift „weit drüber“ mit "
             f"Nullfenster {komma(rfp, 2)}-mal so oft je Knoten wie ohne, der Null-Zug wird {komma(nz, 2)}-mal so oft versucht.")
    b = {k: bilanz(duelle[k]["paare"]) for k in DUELLE_URSACHE}
    np8, np50, voll50 = b["np_pvs_8"], b["np_pvs_50"], b["voll_pvs_50"]
    belegt = np50["von"] > voll50["bis"]
    teil2 = (f"Teil zwei (der Verlust kommt daher) ist {'gestützt' if belegt else 'nicht belegt'}: Ohne Null-Zug und Beschneiden misst das "
             f"Nullfenster {elo_text(np50)} bei 50.000 Knoten ({elo_text(np8)} bei 8.000); in der vollen Engine waren es {elo_text(voll50)}. ")
    if not belegt:
        teil2 += "Die Fehlerbereiche überschneiden sich: Mit 400 Partien lässt sich ein so kleiner Unterschied nicht trennen. Es bleibt eine Vermutung."
    fest = [x for x in zaehler if not x["grenze"]][-1]
    teil0 = (f"Zunächst: Das Nullfenster spart hier wenig. Bei {fest['lauf']} braucht die volle Engine {zahl(fest['mit']['knoten'])} statt "
             f"{zahl(fest['ohne']['knoten'])} Knoten ({prozent(fest['mit']['knoten'], fest['ohne']['knoten'])}), bei {z['lauf']} je Zug kommt sie "
             f"im Mittel bis Tiefe {komma(z['mit']['erreichte_tiefe'], 2)} statt {komma(z['ohne']['erreichte_tiefe'], 2)}.")
    return ("success" if belegt else "warning"), f"{teil0} {teil1} {teil2}"

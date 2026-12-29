"""Rechnet die Messreihen der Demo vorab und schreibt sie nach messung/.

    python tools/messen.py schnell      # Knoten, Zähler, Referenz (wenige Minuten)
    python tools/messen.py partien      # die Partien (Stunden; fortsetzbar, höchstens 4 Threads)
    python tools/messen.py              # beides

1. knoten.json: Knoten über 200 Eröffnungsstellungen mit und ohne Nullfenster, mit und ohne Zugsortierung, Tiefe 1 bis 5.
2. zaehler.json: was die Suche der vollen Engine mit und ohne Nullfenster tut (Beschneiden, Null-Zug), über dieselben Stellungen.
3. referenz.json: wie oft die volle Engine bei fester Tiefe einen Zug wählt, den die Suche ohne Kürzen schlechter bewertet.
4. partien.json: je 200 Eröffnungen mit getauschten Farben, feste Knotenzahl je Zug; gespeichert wird je Eröffnung das
   Ergebnis beider Partien in halben Punkten der Engine mit der Technik.
"""

import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import schachkern  # noqa: E402

import nuf_constants as C  # noqa: E402

ERGEBNIS = ROOT / "messung"
THREADS = int(os.environ.get("NUF_THREADS") or min(4, os.cpu_count() or 1))
BLOCK = 20     # Eröffnungen je Zwischenspeicherung


def zugfolgen() -> list[list[str]]:
    zeilen = (ERGEBNIS / "eroeffnungen_200.txt").read_text(encoding="utf-8").split("\n")
    return [z.split() for z in zeilen if z]


def stellungen() -> list[str]:
    return [schachkern.stand(C.START, z)["fen"] for z in zugfolgen()]


def suchen(fens: list[str], einstellung: str, tiefe: int, knoten: int = 0) -> list[dict]:
    with ThreadPoolExecutor(THREADS) as ex:
        return list(ex.map(lambda f: schachkern.suche(f, einstellung, tiefe, knoten), fens))


# ---------- 1. Knoten ----------


def knoten_zeile(fens: list[str], einstellung: str, tiefe: int) -> dict:
    """Dieselbe Suche mit vollem Fenster („ohne“) und mit Nullfenster („mit“)."""
    ohne, mit = suchen(fens, einstellung, tiefe), suchen(fens, einstellung + ",pvs", tiefe)
    return {
        "tiefe": tiefe,
        "ohne": sum(r["knoten"] for r in ohne),
        "mit": sum(r["knoten"] for r in mit),
        "ohne_ruhe": sum(r["ruheknoten"] for r in ohne),
        "mit_ruhe": sum(r["ruheknoten"] for r in mit),
        "mehr": sum(b["knoten"] > a["knoten"] for a, b in zip(ohne, mit)),
        "median": round(statistics.median(a["knoten"] / b["knoten"] for a, b in zip(ohne, mit)), 5),
        "gleich": sum(a["wert"] == b["wert"] for a, b in zip(ohne, mit)),
        "gleicher_zug": sum(a["zug"] == b["zug"] for a, b in zip(ohne, mit)),
        "nachsuchen": sum(r["statistik"]["pvs_nach"] for r in mit),
    }


def asp_zeile(fens: list[str], tiefe: int) -> dict:
    """Aspirationsfenster mit und ohne Nullfenster, verglichen mit dem vollen Fenster."""
    ohne = suchen(fens, C.SORTIERT, tiefe)
    out = {"tiefe": tiefe, "ohne": sum(r["knoten"] for r in ohne)}
    for name, zusatz in (("asp", ",asp"), ("beide", ",pvs,asp")):
        mit = suchen(fens, C.SORTIERT + zusatz, tiefe)
        out[name] = sum(r["knoten"] for r in mit)
        out[f"{name}_gleich"] = sum(a["wert"] == b["wert"] for a, b in zip(ohne, mit))
        out[f"{name}_fehl"] = sum(r["statistik"]["asp_fehl"] > 0 for r in mit)
    return out


def knoten(tiefen=C.MESS_TIEFEN) -> dict:
    fens = stellungen()
    return {
        "stellungen": len(fens),
        "sortiert": [knoten_zeile(fens, C.SORTIERT, t) for t in tiefen],
        "unsortiert": [knoten_zeile(fens, C.UNSORTIERT, t) for t in tiefen if t <= C.UNSORTIERT_BIS],
        "ohne_ruhesuche": [knoten_zeile(fens, C.OHNE_RUHE, t) for t in tiefen if t <= C.UNSORTIERT_BIS],
        "tabelle": [knoten_zeile(fens, "qs,order,tt,eval=full", t) for t in tiefen],
        "aspiration": [asp_zeile(fens, t) for t in tiefen if t >= C.ASP_AB],
    }


# ---------- 2. Zähler der vollen Engine ----------


def zaehler_zeile(fens: list[str], name: str, tiefe: int, grenze: int) -> dict:
    out = {"lauf": name, "tiefe": tiefe, "grenze": grenze}
    for seite, einstellung in (("mit", C.VOLL), ("ohne", C._ohne(C.VOLL, "pvs"))):
        ergebnisse = suchen(fens, einstellung, tiefe, grenze)
        werte = {k: sum(r["statistik"][k] for r in ergebnisse) for k in C.ZAEHLER}
        werte["knoten"] = sum(r["knoten"] for r in ergebnisse)
        werte["erreichte_tiefe"] = round(sum(r["tiefe"] for r in ergebnisse) / len(ergebnisse), 3)
        out[seite] = werte
    return out


def zaehler(laeufe=C.ZAEHL_LAEUFE) -> list[dict]:
    fens = stellungen()
    return [zaehler_zeile(fens, *lauf) for lauf in laeufe]


# ---------- 3. Abstand zur Suche ohne Kürzen ----------


def referenzwerte(fens: list[str], tiefe: int) -> list[dict]:
    """Je Stellung {Zug: Wert} für jeden ersten Zug bei fester Tiefe, ohne Kürzen und Weglassen."""
    with ThreadPoolExecutor(THREADS) as ex:
        return list(ex.map(lambda f: {z: w for z, w, _, _ in schachkern.wurzelzuege(f, C.REFERENZ, tiefe)}, fens))


def referenz(anzahl: int | None = None, tiefe: int = C.REFERENZ_TIEFE) -> dict:
    """Je Stellung: um wie viel die Suche ohne Kürzen den Zug der vollen Engine schlechter bewertet als ihren besten (Hundertstel)."""
    fens = stellungen()[:anzahl]
    ref = referenzwerte(fens, tiefe)
    out = {"tiefe": tiefe, "stellungen": len(fens)}
    for seite, einstellung in (("mit", C.VOLL), ("ohne", C._ohne(C.VOLL, "pvs"))):
        wahl = [r["zug"] for r in suchen(fens, einstellung, tiefe)]
        out[seite] = [max(r.values()) - r[z] for r, z in zip(ref, wahl)]
    return out


# ---------- 4. Partien ----------


def partien(duell: dict, eroeffnungen: list[list[str]], threads: int = THREADS) -> list[str]:
    paare = schachkern.duell(duell["a"], duell["b"], eroeffnungen, duell["knoten"], threads)
    return [f"{x}{y}" for x, y in paare]


def alle_partien() -> None:
    """Spielt jedes Duell aus C.DUELLE und speichert nach jedem Block; ein abgebrochener Lauf setzt dort fort."""
    pfad = ERGEBNIS / "partien.json"
    fertig = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else []
    eroeffnungen = zugfolgen()
    for duell in C.DUELLE:
        eintrag = next((d for d in fertig if d["kurz"] == duell["kurz"]), None)
        if eintrag is None:
            eintrag = {**duell, "paare": []}
            fertig.append(eintrag)
        while len(eintrag["paare"]) < len(eroeffnungen):
            start = time.time()
            n = len(eintrag["paare"])
            eintrag["paare"] += partien(duell, eroeffnungen[n:n + BLOCK])
            schreibe("partien.json", fertig, leise=True)
            print(duell["kurz"], len(eintrag["paare"]), f"{time.time() - start:.0f}s", flush=True)


def schreibe(name: str, daten, leise: bool = False) -> None:
    neu = ERGEBNIS / (name + ".neu")      # erst daneben schreiben, dann ersetzen: ein Abbruch hinterlässt keine halbe Datei
    neu.write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(neu, ERGEBNIS / name)
    if not leise:
        print(name, "geschrieben", flush=True)


if __name__ == "__main__":
    was = sys.argv[1] if len(sys.argv) > 1 else "alles"
    if was in ("alles", "schnell"):
        schreibe("knoten.json", knoten())
        schreibe("zaehler.json", zaehler())
        schreibe("referenz.json", referenz())
    if was in ("alles", "partien"):
        alle_partien()

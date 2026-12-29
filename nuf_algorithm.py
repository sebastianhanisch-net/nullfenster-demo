"""Suche mit und ohne Nullfenster und Aspirationsfenster über den Rechenkern `schachkern` (Rust)."""

from __future__ import annotations

import schachkern

import nuf_constants as C


def einstellung(pvs: bool, asp: bool) -> str:
    return C.BASIS + (",pvs" if pvs else "") + (",asp" if asp else "")


def stand(stellung: str, zuege: tuple = ()) -> dict:
    d = schachkern.stand(C.STELLUNGEN[stellung][1], list(zuege))
    d["gespielt"] = list(zuege)
    return d


def suche(fen: str, tiefe: int, pvs: bool, asp: bool, zuege: tuple = ()) -> dict:
    """`zuege`: seit `fen` gespielte Züge. Die Suche sieht damit, welche Stellungen schon da waren (Wiederholung zählt als Remis)."""
    return schachkern.suche(fen, einstellung(pvs, asp), tiefe, 0, list(zuege))


def protokoll(fen: str, tiefe: int, pvs: bool, asp: bool, zuege: tuple = ()) -> dict:
    """Die Züge an der Wurzel in der letzten Tiefe: je Zug alle Suchen mit Fenster und Ergebnis."""
    return schachkern.protokoll(fen, einstellung(pvs, asp), tiefe, 0, zuege=list(zuege))

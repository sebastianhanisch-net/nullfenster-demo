"""Diagramm (Achsen gesperrt)."""

from __future__ import annotations

import plotly.graph_objects as go

REIHEN = (
    ("sortiert", "mit Zugsortierung", "#1f6fb2", "solid"),
    ("unsortiert", "ohne Zugsortierung", "#c0392b", "dash"),
    ("ohne_ruhesuche", "mit Sortierung, ohne Ruhesuche", "#7a7a7a", "dot"),
)


def faktor_verlauf(daten: dict) -> go.Figure:
    """Knoten mit vollem Fenster geteilt durch Knoten mit Nullfenster je Tiefe (Median über die Stellungen)."""
    fig = go.Figure()
    for schluessel, name, farbe, strich in REIHEN:
        zeilen = daten[schluessel]
        fig.add_trace(go.Scatter(x=[z["tiefe"] for z in zeilen], y=[z["median"] for z in zeilen], mode="lines+markers", name=name,
                                 line=dict(color=farbe, dash=strich), marker=dict(size=9),
                                 hovertemplate="Tiefe %{x}: %{y:.2f}<extra>" + name + "</extra>"))
    fig.add_hline(y=1, line=dict(color="#999999", width=1))
    fig.update_layout(height=300, margin=dict(l=8, r=8, t=8, b=8), separators=",.", legend=dict(orientation="h", y=1.25))
    fig.update_xaxes(title="Suchtiefe", fixedrange=True, dtick=1)
    fig.update_yaxes(title="Faktor (über 1: gespart)", fixedrange=True)
    return fig

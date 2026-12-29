"""Nullfenster: warum oft die Frage „besser als das Beste bisher?“ reicht - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Alpha-Beta mit vollem Fenster gegen Nullfenster-Suche (PVS) und Aspirationsfenster: jede Frage an der Wurzel, Nachsuchen, Knoten,
dazu gemessene Partien. Rechenkern: `schachkern` (Rust).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import nuf_algorithm as A
import nuf_constants as C
import nuf_evaluation as E
from nuf_layout import dunkles_design, kopf_css
from nuf_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from nuf_visualization import faktor_verlauf
from schach_brett import am_zug, brett, notation, variante_text
from schach_pdf import bericht
from schach_wert import zahl

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Nullfenster – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Suche …", max_entries=300)
def _suche(start_fen, tiefe, pvs, asp, zuege):
    return A.suche(start_fen, tiefe, pvs, asp, zuege)


@st.cache_data(show_spinner="Protokolliere jede Frage …", max_entries=300)
def _protokoll(start_fen, tiefe, pvs, asp, zuege):
    return A.protokoll(start_fen, tiefe, pvs, asp, zuege)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nuf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🪟 Nullfenster: besser als bisher?")
st.markdown(
    """
Eine Schachsuche muss am Ende nur den **besten** Zug kennen. Für alle anderen genügt der Beweis, dass sie **nicht besser** sind. Die
**Nullfenster-Suche** stellt deshalb nach dem ersten Zug nur noch die Ja-Nein-Frage „besser als das Beste bisher?“ und sucht nur dann noch einmal
genau, wenn die Antwort Ja ist. Vergleichen Sie beides an derselben Stellung. Weiter unten: drei Experimente, **🚧 Wann nicht?** und die
**📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das Nullfenster", expanded=True):
    st.markdown(
        """
1. **Alpha-Beta** sucht mit einem **Fenster** aus zwei Grenzen: Alpha ist, was die Seite am Zug schon sicher hat, Beta, was der Gegner ihr
   höchstens lässt. Was außerhalb liegt, muss nicht genau bekannt sein; dort darf die Suche abbrechen.
2. Der **erste** Zug wird mit dem ganzen Fenster gesucht und liefert einen Wert.
3. Jeder **weitere** Zug bekommt ein Fenster ohne Platz zwischen den Grenzen, das **Nullfenster**: nur „besser als der Wert bisher, ja oder nein?“
   Das Kürzel dafür ist **PVS** (englisch Principal Variation Search).
4. Heißt die Antwort **Ja**, muss der Zug noch einmal mit weitem Fenster gesucht werden (**Nachsuche**). Gute Zugsortierung macht das seltener.
5. Das **Aspirationsfenster** ist die zweite Idee: Die Suche rät, dass der neue Wert nahe am Wert der vorigen Tiefe liegt (±0,4 Bauern), und
   sucht nur in diesem Bereich. Liegt der Wert außerhalb, wird die Tiefe neu gesucht.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Stellung, Tiefe und Fenster wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    stellung = st.selectbox("Stellung", list(C.STELLUNGEN), format_func=lambda k: C.STELLUNGEN[k][0], key="stellung_select")
    tiefe = st.slider("Suchtiefe (Halbzüge)", *bounds("tiefe_slider"), key="tiefe_slider",
                      help="So viele Züge hintereinander rechnet die Hauptsuche. Ein Halbzug ist ein Zug einer Seite.")
    pvs = st.toggle("Nullfenster (PVS)", key="pvs_toggle", help="Nach dem ersten Zug nur noch fragen: besser als das Beste bisher?")
    asp = st.toggle("Aspirationsfenster", key="asp_toggle",
                    help="Ab Tiefe 4 nur in einem Bereich um den Wert der vorigen Tiefe suchen (±0,4 Bauern).")
    st.caption("Die Engine hier: Ruhesuche (Schlagzüge werden zu Ende gerechnet), Zugsortierung, Bewertung von Hand. Ohne Stellungstabelle und "
               "ohne Beschneiden, damit die Fenster am Wert nichts ändern, nur an der Knotenzahl.")

sync_query_params({"stellung_select": stellung, "tiefe_slider": int(tiefe), "pvs_toggle": bool(pvs), "asp_toggle": bool(asp)})
tiefe = int(tiefe)

if st.session_state.get("nuf_fuer") != stellung:
    st.session_state["nuf_fuer"] = stellung
    st.session_state["nuf_zuege"] = []
zuege = tuple(st.session_state.setdefault("nuf_zuege", []))

stand = A.stand(stellung, zuege)
fen = stand["fen"]
legal = stand["legal"]
ende = stand["ende"]
voll = None if ende else _suche(C.STELLUNGEN[stellung][1], tiefe, False, False, zuege)
aktuell = None if ende else _suche(C.STELLUNGEN[stellung][1], tiefe, pvs, asp, zuege)


def _ziehen(zug):
    st.session_state["nuf_zuege"] = [*st.session_state["nuf_zuege"], zug]


def _zurueck(alle):
    st.session_state["nuf_zuege"] = [] if alle else st.session_state["nuf_zuege"][:-1]


def _fenster_name(pvs, asp):
    if pvs and asp:
        return "Nullfenster und Aspirationsfenster"
    if pvs:
        return "Nullfenster"
    if asp:
        return "Aspirationsfenster"
    return "volles Fenster"


# --- Brett ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ♞ Brett")
links, rechts = st.columns([3, 2])
with links:
    variante = aktuell["variante"] if aktuell else []
    st.plotly_chart(brett(fen, letzter=zuege[-1] if zuege else None, pfeile=tuple(variante[:4])), width="stretch", key="nuf_brett",
                    config={"displayModeBar": False})
    st.caption("Pfeile: die ersten Züge der Variante, die die Engine für beide Seiten erwartet.")
with rechts:
    st.markdown(f"**Am Zug:** {am_zug(fen)}" + (" · **Schach!**" if stand["schach"] else ""))
    if ende:
        st.info({
            "matt": "**Schachmatt.**",
            "patt": "**Patt** – remis.",
            "50": "**50-Züge-Regel** – remis.",
            "dreifach": "**Dreimal dieselbe Stellung** – remis.",
            "material": "**Zu wenig Material** – remis.",
        }[ende])
    else:
        zug = aktuell["zug"]
        st.markdown(f"**Die Engine würde spielen:** {notation(fen, zug)}")
        st.button("Engine zieht diesen Zug", on_click=_ziehen, args=(zug,), width="stretch", key="nuf_engine", type="primary")
        eigener = st.selectbox("Oder selbst ziehen", sorted(legal), format_func=lambda z: notation(fen, z), key=f"nuf_zugwahl_{stellung}_{len(zuege)}")
        st.button("Ziehen", on_click=_ziehen, args=(eigener,), width="stretch", key="nuf_ziehen")
    b1, b2 = st.columns(2)
    b1.button("Zug zurück", on_click=_zurueck, args=(False,), disabled=not zuege, width="stretch", key="nuf_zurueck")
    b2.button("Von vorn", on_click=_zurueck, args=(True,), disabled=not zuege, width="stretch", key="nuf_vorn")
    if zuege:
        st.caption("Gespielt: " + " · ".join(variante_text(C.STELLUNGEN[stellung][1], list(zuege))))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Volles Fenster gegen Ihre Fenster bei Tiefe {tiefe}")
if ende:
    st.info("Die Partie ist zu Ende; „Zug zurück“ oder „Von vorn“ setzt die Suche fort.")
else:
    spalten = st.columns(2)
    for spalte, e, titel, vergleich in ((spalten[0], voll, "Volles Fenster (Alpha-Beta)", False),
                                        (spalten[1], aktuell, f"Ihre Einstellung: {_fenster_name(pvs, asp)}", True)):
        with spalte:
            st.markdown(f"**{titel}**")
            st.metric("Bester Zug", notation(fen, e["zug"]))
            st.metric("Wert", E.punkte(e["wert"]))
            st.metric("Angesehene Knoten", zahl(e["knoten"]),
                      delta=E.prozent(e["knoten"], voll["knoten"]) if vergleich and (pvs or asp) else None, delta_color="inverse")
    st.caption("Ein Knoten ist eine angesehene Stellung. Gezählt wird über alle Tiefen bis zur gewählten, die Ruhesuche eingeschlossen.")
    if aktuell["zug"] != voll["zug"] and aktuell["wert"] == voll["wert"]:
        st.caption("Die Züge sind verschieden, der Wert ist gleich: Bei Gleichstand kann die Reihenfolge der Fragen entscheiden, welcher zuerst da war.")

    st.markdown("### 🔍 Die Fragen an der Wurzel, Zug für Zug")
    fenster = E.asp_fenster(aktuell["verlauf"], asp)
    if fenster:
        unten, oben, ausgang = fenster
        spanne = f"{E.punkte(unten)} bis {E.punkte(oben)}"
        if ausgang == "getroffen":
            st.success(f"Aspirationsfenster {spanne}: Der Wert {E.punkte(aktuell['wert'])} liegt darin, ein Durchlauf hat gereicht.")
        else:
            st.warning(f"Aspirationsfenster {spanne}: Der Wert {E.punkte(aktuell['wert'])} liegt {'darunter' if ausgang == 'darunter' else 'darüber'}. "
                       "Die Tiefe wurde mit vollem Fenster neu gesucht; die Tabelle zeigt diesen zweiten Durchlauf.")
    elif asp and tiefe < C.ASP_AB:
        st.info(f"Das Aspirationsfenster wirkt erst ab Tiefe {C.ASP_AB}.")

    protokoll = _protokoll(C.STELLUNGEN[stellung][1], tiefe, pvs, asp, zuege)
    zeilen = protokoll["zeilen"]
    reihen = []
    for nr, z in enumerate(zeilen, start=1):
        erste = z["versuche"][0] if z["versuche"] else None
        reihen.append({
            "Nr.": nr,
            "Zug": notation(fen, z["zug"]),
            "Frage": E.frage_text(erste[1], erste[2]) if erste else "nicht gefragt",
            "Antwort": E.antwort_text(erste[1], erste[2], erste[3]) if erste else "–",
            "Nachsuche": E.nachsuche_text(z["versuche"]),
            "Knoten": zahl(z["knoten"]),
        })
    st.dataframe(reihen, hide_index=True, width="stretch", height=min(38 + 35 * len(reihen), 420))
    st.caption("Reihenfolge der Züge: zuerst der beste Zug der vorigen Tiefe, dann Schlagzüge, dann die übrigen. Frage und Antwort gelten für die "
               "Seite am Zug, in Bauern. „besser als +0,41?“ ist das Nullfenster. „höchstens“ und „mindestens“ sind Schranken: genauer wollte "
               "die Suche es nicht wissen. „Nachsuche“: die zweite Frage mit weitem Fenster.")

    pdf_zeilen = [f"Stellung: {C.STELLUNGEN[stellung][0]}", f"FEN: {fen}", f"Tiefe: {tiefe}"]
    for e, titel in ((voll, "Volles Fenster"), (aktuell, f"Mit {_fenster_name(pvs, asp)}")):
        pdf_zeilen.append(f"{titel}: {notation(fen, e['zug'])}, Wert {E.punkte(e['wert'])}, {zahl(e['knoten'])} Knoten, "
                          f"Variante {' '.join(variante_text(fen, e['variante']))}")
    st.download_button(
        "📄 Fragen und Antworten als PDF",
        data=lambda: bericht("Nullfenster", fen, pdf_zeilen, ["Nr.", "Zug", "Frage", "Antwort", "Nachsuche", "Knoten"],
                             [[str(r["Nr."]), r["Zug"], r["Frage"], r["Antwort"], r["Nachsuche"], r["Knoten"]] for r in reihen]),
        file_name="nullfenster.pdf", mime="application/pdf", key="nuf_pdf",
    )

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Warum reicht oft die Frage „besser als das Beste bisher?“")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu wählen.")
else:
    art, text = E.verdikt(pvs, asp, E.zaehle_fragen(zeilen), voll["knoten"], aktuell["knoten"], voll["wert"], aktuell["wert"])
    getattr(st, art)(text)
    st.markdown("Weil für die meisten Züge ein **Nein** genügt: Zu zeigen, dass ein Zug nicht besser ist, ist billiger als seinen genauen Wert zu "
                "bestimmen. Zusätzliche Arbeit machen die Züge, die doch besser sind: Sie werden noch einmal gesucht. Ob es sich insgesamt lohnt, "
                "hängt an Tiefe und Ruhesuche (erstes Experiment unten).")

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Wie viel spart es, und hängt das an der Zugsortierung?")
knoten = E.lade("knoten.json")
st.caption(f"{knoten['stellungen']} Stellungen nach je sechs zufälligen, ungefähr ausgeglichenen Eröffnungszügen; volles Fenster gegen Nullfenster, "
           "Knoten zusammengezählt mit allen flacheren Tiefen davor, ohne Stellungstabelle, vorab gerechnet (tools/messen.py).")
st.plotly_chart(faktor_verlauf(knoten), width="stretch", key="nuf_faktor", config={"displayModeBar": False})
st.dataframe(
    [{"Sortierung": name, "Tiefe": z["tiefe"], "Voll": zahl(z["ohne"]), "Nullfenster": zahl(z["mit"]), "Faktor": E.komma(z["median"], 2),
      "Teurer": z["mehr"]}
     for name, schluessel in (("ja", "sortiert"), ("nein", "unsortiert"), ("ja, ohne Ruhesuche", "ohne_ruhesuche")) for z in knoten[schluessel]],
    hide_index=True, width="stretch",
)
st.caption("„Voll“ und „Nullfenster“: Knoten über alle Stellungen. „Faktor“: Median von Voll durch Nullfenster je Stellung (über 1: gespart). "
           f"„Teurer“: in wie vielen der {knoten['stellungen']} Stellungen das Nullfenster mehr Knoten braucht. Ohne Sortierung und ohne Ruhesuche "
           f"nur bis Tiefe {C.UNSORTIERT_BIS}.")
art, text = E.verdikt_knoten(knoten)
getattr(st, art)(text)
art, text = E.verdikt_ruhe(knoten)
getattr(st, art)(text)
st.markdown("**Und das Aspirationsfenster?** Dieselben Stellungen mit guter Sortierung:")
st.dataframe(
    [{"Tiefe": z["tiefe"], "Voll": zahl(z["ohne"]), "Aspiration": zahl(z["asp"]), "beide": zahl(z["beide"]), "neu gesucht": z["asp_fehl"]}
     for z in knoten["aspiration"]],
    hide_index=True, width="stretch",
)
st.caption("„beide“: Aspirations- und Nullfenster. „neu gesucht“: Stellungen, in denen das Aspirationsfenster mindestens einmal nicht gepasst hat.")

st.subheader("🔬 Experiment: Was bringt es im Spiel?")
duelle = {d["kurz"]: d for d in E.lade("partien.json")}
st.caption("Je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug für beide Seiten; vorab gerechnet (tools/messen.py). "
           "„Stand“: Ruhesuche, Zugsortierung, Stellungstabelle, Bewertung. „Voll“: dazu Nullfenster, Aspiration, Null-Zug, Beschneiden, Kürzen "
           "später Züge, Schachverlängerung und Abtauschwert; Bewertung von Hand, ohne gelernte Gewichte und ohne Netz.")
st.dataframe(E.partien_tabelle(duelle, E.DUELLE_SPIEL), hide_index=True, width="stretch")
art, text = E.verdikt_partien(duelle)
getattr(st, art)(text)
st.caption("Elo aus Sicht der Engine mit der Technik gegen dieselbe Engine ohne sie; S / R / N: Siege, Remis, Niederlagen. Keine Angabe zur "
           "Spielstärke gegen Menschen oder andere Programme.")

st.subheader("🔬 Experiment: Woran liegt es in der vollen Engine?")
st.markdown(
    "Die volle Engine lässt Knoten aus, wenn die Stellung schon **weit über der oberen Grenze** liegt oder selbst **Nichtstun** (ein "
    "**Null-Zug**: einmal nicht ziehen) sie nicht unter die Grenze bringt. Beides braucht eine endliche obere Grenze. **Vermutung:** Das "
    "Nullfenster setzt überall enge Grenzen, also greifen diese Abkürzungen öfter, und die Suche übersieht mehr."
)
zaehler = E.lade("zaehler.json")
st.dataframe(E.zaehler_tabelle(zaehler), hide_index=True, width="stretch")
st.caption("Volle Engine über die 200 Stellungen, mit („Null“) und ohne („Voll“) Nullfenster. „weit drüber“ und „Null-Zug“: wie oft je 1.000 Knoten "
           "die Suche so abgebrochen bzw. einen Null-Zug versucht hat. „Tiefe“: im Mittel erreichte Suchtiefe. „Lauf“: feste Suchtiefe oder feste Knotenzahl je Stellung.")
referenz = E.lade("referenz.json")
mit, ohne = E.abstand(referenz["mit"]), E.abstand(referenz["ohne"])
st.caption(f"Gegenprobe bei fester Tiefe {referenz['tiefe']}: Eine Suche ohne Null-Zug, Beschneiden und Kürzen (Abtauschwert und Schachverlängerung "
           f"bleiben) bewertet den von der vollen Engine gewählten Zug in {mit['schlechter']} (mit Nullfenster) bzw. {ohne['schlechter']} (ohne) der "
           f"{referenz['stellungen']} Stellungen schlechter als ihren eigenen besten, über alle Stellungen gemittelt um "
           f"{E.komma(mit['mittel'] / 100, 2)} bzw. {E.komma(ohne['mittel'] / 100, 2)} Bauern. Um mindestens einen halben Bauern: "
           f"{mit['halber_bauer']} bzw. {ohne['halber_bauer']}.")
st.markdown("**Partien ohne diese Abkürzungen** (Nullfenster gegen volles Fenster):")
st.dataframe([{k: v for k, v in z.items() if k != "Technik"} for z in E.partien_tabelle(duelle, E.DUELLE_URSACHE)], hide_index=True, width="stretch")
art, text = E.verdikt_ursache(zaehler, duelle)
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wann nicht?")
st.markdown(
    """
| Grenze | Was passiert | Was hilft |
|---|---|---|
| **Schlechter erster Zug** | Spätere Züge sind besser und werden nachgesucht (Preset „Erster Zug schlecht“) | gute **Zugsortierung** |
| **Flache Suche** | Bei Tiefe 1 und 2 braucht das Nullfenster (mit Sortierung) hier in mehr als der Hälfte der Stellungen mehr Knoten | größere Suchtiefe |
| **Ohne Ruhesuche** | In Experiment 1 kostet es dort im Median mehr, als es spart | die Ruhesuche gehört dazu |
| **Volle Engine** | Bei 50.000 Knoten je Zug war sie mit Nullfenster schwächer (Experiment 2) | messen statt annehmen |
| **Aspiration** | Liegt der Wert außerhalb, wird die ganze Tiefe neu gesucht (Preset „verfehlt“) | das Fenster schrittweise öffnen (Stockfish) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Alpha-Beta** berechnet $v = F(s, \alpha, \beta)$ aus Sicht der Seite am Zug: Liegt der wahre Wert zwischen $\alpha$ und $\beta$, ist $v$ genau;
$v \le \alpha$ heißt „höchstens $v$“, $v \ge \beta$ heißt „mindestens $v$“. Negamax: $F(s,\alpha,\beta) = \max_z -F(z(s), -\beta, -\alpha')$ mit
$\alpha'$ als laufendem Bestwert, Abbruch sobald $\alpha' \ge \beta$.

**Nullfenster-Suche (PVS).** Erster Zug mit $(\alpha, \beta)$. Jeder weitere Zug mit $(\alpha', \alpha'+1)$ (Werte sind ganze Hundertstelbauern,
dazwischen liegt nichts). Ergibt das $w \le \alpha'$, ist der Zug erledigt. Ist $\alpha' < w < \beta$, folgt die Nachsuche mit $(\alpha', \beta)$.

**Aspirationsfenster.** Ab Tiefe 4 beginnt die Wurzel mit $(v_{d-1} - 40,\ v_{d-1} + 40)$; fällt das Ergebnis heraus, wird mit
$(-\infty, \infty)$ neu gesucht.

**Warum ein Nein billiger ist.** Im Idealfall (bester Zug stets zuerst) untersucht Alpha-Beta bei $W$ Zügen und Tiefe $D$ nur
$W^{\lceil D/2 \rceil} + W^{\lfloor D/2 \rfloor} - 1$ Endstellungen (Knuth und Moore, zitiert bei T. A. Marsland, *A Review of Game-Tree Pruning*,
1986). Marsland beschreibt den Grundgedanken so: Es ist billiger zu zeigen, dass ein Teilbaum schlechter ist, als seinen genauen Wert zu
bestimmen. In seinem Vergleich (einfaches Programm, mit schrittweisem Vertiefen) war PVS dem Aspirationsfenster überlegen.

**Stockfish** ([search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp)) sucht mit
vollem Fenster nur den ersten Zug eines Knotens der Hauptvariante und einen Zug erneut, wenn das Nullfenster Ja sagt, sonst mit
Nullfenster; an der Wurzel
öffnet es das Aspirationsfenster bei Fehlversuchen schrittweise weiter.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)

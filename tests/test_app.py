"""AppTest: Standard, jedes Preset, jede Stellung, jeder Knopf, Ziehen, Spielende, Permalink."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import nuf_constants as C

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "600"))


def _app(**adresse) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in adresse.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _werte(at):
    return [m.value for m in at.metric]


def _preset(at, name):
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    return at


def _protokolltabelle(at):
    return at.dataframe[0].value


def test_start_zeigt_beide_ergebnisse_und_das_verdikt():
    at = _app()
    assert _werte(at)[0] == _werte(at)[3] and _werte(at)[1] == _werte(at)[4]     # gleicher Zug, gleicher Wert
    assert any("Das Nullfenster spart hier" in s.value for s in at.success)
    tabelle = _protokolltabelle(at)
    assert tabelle["Frage"].iloc[0] == "Wie gut?" and tabelle["Frage"].iloc[1].startswith("besser als")


def test_ohne_schalter_ist_alles_alpha_beta():
    at = _app()
    at.sidebar.toggle(key="pvs_toggle").set_value(False).run()
    assert not at.exception
    assert _werte(at)[:3] == _werte(at)[3:6]
    assert any("Beide Schalter sind aus" in i.value for i in at.info)
    assert not any(t.startswith("besser als") for t in _protokolltabelle(at)["Frage"])


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    _preset(_app(), name)


def test_aspiration_getroffen_und_verfehlt():
    at = _preset(_app(), "Aspirationsfenster trifft")
    assert any("liegt darin" in s.value for s in at.success)
    at = _preset(at, "Aspirationsfenster verfehlt")
    assert any("Die Tiefe wurde mit vollem Fenster neu gesucht" in w.value for w in at.warning)


def test_aspiration_bei_kleiner_tiefe_sagt_bescheid():
    at = _app(tiefe="3", asp="1")
    assert any("erst ab Tiefe 4" in i.value for i in at.info)


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_laeuft(stellung):
    at = _app(pos=stellung, tiefe="3")
    assert at.sidebar.selectbox(key="stellung_select").value == stellung


@pytest.mark.parametrize("tiefe", [C.TIEFE_MIN, C.TIEFE_MAX])
def test_tiefe_an_den_grenzen_mit_beiden_fenstern(tiefe):
    at = _app(tiefe=str(tiefe), pos="kiwipete", pvs="1", asp="1")
    assert at.sidebar.slider(key="tiefe_slider").value == tiefe and at.metric


def test_jeder_knopf_im_hauptbereich_laeuft():
    anzahl = len(_app().main.button)
    for i in range(anzahl):
        at = _app()
        if at.main.button[i].disabled:
            continue
        at.main.button[i].click().run()
        assert not at.exception


def test_engine_zieht_und_zurueck():
    at = _app()
    at.button(key="nuf_engine").click().run()
    assert any("Gespielt:" in c.value for c in at.caption)
    at.button(key="nuf_zurueck").click().run()
    assert not any("Gespielt:" in c.value for c in at.caption)


def test_bis_zum_matt_spielen():
    at = _app(pos="matt1", tiefe="1")
    at.button(key="nuf_engine").click().run()
    assert not at.exception and any("Schachmatt" in i.value for i in at.info) and not at.metric
    at.button(key="nuf_vorn").click().run()
    assert at.metric


def test_permalink_begrenzt_und_uebergeht_unsinn():
    at = _app(tiefe="99", pos="gibtsnicht", pvs="vielleicht", asp="1")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MAX
    assert at.sidebar.selectbox(key="stellung_select").value == "mittelspiel"     # unbekannte Stellung: Standardwert
    assert at.sidebar.toggle(key="pvs_toggle").value is True
    assert at.sidebar.toggle(key="asp_toggle").value is True

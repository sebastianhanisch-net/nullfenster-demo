"""Presets: vollständig, Werte gültig, Voreinstellung = Standardwerte."""

import pytest

import nuf_constants as C
import nuf_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]
    assert 4 <= len(C.PRESETS) <= 5


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert preset["stellung"] in C.STELLUNGEN and C.TIEFE_MIN <= preset["tiefe"] <= C.TIEFE_MAX
        assert isinstance(preset["pvs"], bool) and isinstance(preset["asp"], bool)


def test_voreinstellung_gleich_standardwerte():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())


def test_setting_specs_decken_alle_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("key", ["pvs_toggle", "asp_toggle"])
@pytest.mark.parametrize("text, wert", [("True", True), ("false", False), ("1", True), ("0", False)])
def test_wahrheitswerte_aus_der_adresszeile(key, text, wert):
    assert P.SETTING_SPECS[key].caster(text) is wert


def test_unsinn_aus_der_adresszeile_wird_abgelehnt():
    with pytest.raises(ValueError):
        P.SETTING_SPECS["pvs_toggle"].caster("vielleicht")

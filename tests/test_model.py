"""The estimate: λ, κ, the light, the lines of a report, the union across documents."""

from __future__ import annotations

import copy
import json

import identicalc
from identicalc import features
from identicalc.model import (
    BITS_YEAR,
    DIAGNOSIS,
    GREEN,
    PLACE,
    RED,
    SEX,
    YELLOW,
    Estimate,
    Feature,
    Marker,
    light_name,
    light_text,
    merge,
)

WEITNAU = "097805745144"  # 5,270 inhabitants
AUGSBURG = "097610000000"  # 301,786 inhabitants


def test_thresholds_and_kappa() -> None:
    assert Estimate(reference=1000).light == GREEN
    e = Estimate(reference=100)
    e.features.append(Feature("x", PLACE, "x", 4.0))  # λ = 100 / 16 = 6.25
    assert e.light == YELLOW and 0.09 < e.kappa < 0.2
    e.features.append(Feature("y", PLACE, "y", 1.0))  # λ = 3.1
    assert e.light == RED and "ROT" in e.short() and "RED" in e.short("en")
    nothing = Estimate()
    assert nothing.bits == 0 and nothing.light == GREEN and nothing.kappa < 0.001
    assert nothing.dominant is None
    assert light_name(GREEN) == "gruen" and light_name(GREEN, "en") == "green"
    assert light_text(GREEN) == "λ ≥ 11 (κ ≤ 0,09, EMA-Niveau)"
    assert light_text(YELLOW, "en").startswith("5 ≤ λ < 11")


def test_a_village_and_a_city() -> None:
    weitnau = identicalc.municipality(WEITNAU)
    augsburg = identicalc.municipality(AUGSBURG)
    assert weitnau is not None and augsburg is not None
    village = Estimate([features.sex(), features.birth_year("[geb. 1959]"),
                        features.place(weitnau, identicalc.REFERENCE_GERMANY, "Weitnau")])
    assert abs(village.bits - (1 + BITS_YEAR + 14.0)) < 0.2 and village.light == GREEN
    assert village.dominant is not None and village.dominant.category == PLACE
    city = Estimate([features.sex(), features.place(augsburg, identicalc.REFERENCE_GERMANY)])
    assert city.lam > village.lam > 11


def test_the_lines_and_the_dict_in_both_languages() -> None:
    weitnau = identicalc.municipality(WEITNAU)
    assert weitnau is not None
    e = Estimate([features.sex(), features.place(weitnau, 1_000_000, "aus Weitnau")],
                 [m for m in [features.small_place(weitnau, "Weitnau")] if m], reference=1_000_000,
                 date_mentions=2)
    german, english = e.as_lines(), e.as_lines("en")
    assert german[0].startswith("Restrisiko (Schätzung") and "Referenz 1.000.000" in german[1]
    assert "  • Ort Weitnau (5.270 Einwohner): 7.6 Bit" in german
    assert "  • Place Weitnau (5,270 inhabitants): 7.6 bits" in english
    assert any(line.startswith("  ! Name of a municipality under 20,000") for line in english)
    assert german[-1].startswith("  2 exakte Datumsangabe(n)")
    d = e.as_dict("en")
    assert d["light"] == e.light and d["identicalc"] == identicalc.__version__
    assert d["features"][1]["description"] == "Place Weitnau (5,270 inhabitants)"
    assert d["model"] == "k-map estimate (synthesis, not a standard)"
    json.dumps(d)  # JSON-ready
    again = Estimate.from_dict(e.as_dict())
    assert again.as_lines("en") == english  # the English form travels with the German one
    assert again.short() == e.short() and again.date_mentions == 2
    assert copy.deepcopy(e).as_lines("en") == english


def test_union_with_earlier_documents() -> None:
    weitnau = identicalc.municipality(WEITNAU)
    augsburg = identicalc.municipality(AUGSBURG)
    huntington = identicalc.disease("399")
    assert weitnau and augsburg and huntington
    a = Estimate([features.sex(), features.place(augsburg, identicalc.REFERENCE_GERMANY)])
    b = Estimate([features.sex(), features.rare_disease(huntington)])
    earlier = [features.place(weitnau, identicalc.REFERENCE_GERMANY)]
    total = merge([a, b], earlier, 3)
    assert total.earlier == 3
    places = [m for m in total.features if m.category == PLACE]
    assert sum(m.counted for m in places) == 1 and max(places, key=lambda m: m.bits).counted
    assert any(m.category == DIAGNOSIS and m.counted for m in total.features)
    assert len([m for m in total.features if m.category == SEX]) == 1


def test_union_takes_the_highest_weight_per_key() -> None:
    """Per key the highest weight stays, in the position of its first appearance and counted
    again; flags are kept once per key; reference and date counts are merged."""
    a = Estimate(features=[Feature("place:x", PLACE, "x", 4.0), Feature(SEX, SEX, "g", 1.0)],
                 markers=[Marker("occupation", "first")], reference=1000, date_mentions=1)
    b = Estimate(features=[Feature("place:x", PLACE, "x", 9.0, counted=False)],
                 markers=[Marker("occupation", "second")], reference=500, date_mentions=2)
    total = merge([a, b])
    assert [(m.key, m.bits, m.counted) for m in total.features] == [
        ("place:x", 9.0, True), (SEX, 1.0, True)]
    assert [mk.text for mk in total.markers] == ["first"]
    assert total.reference == 500 and total.date_mentions == 3 and total.earlier == 0

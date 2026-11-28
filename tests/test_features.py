"""What each quasi-identifier weighs, and the data it is weighed by."""

from __future__ import annotations

import math

import identicalc
from identicalc import features
from identicalc.data import Disease, Municipality, sources
from identicalc.model import BIRTH, BITS_AGE_AND_DATE, BITS_YEAR, DIAGNOSIS, PLACE, SEX


def test_the_data_and_its_sources() -> None:
    assert len(identicalc.municipalities()) > 10_000 and len(identicalc.diseases()) > 15_000
    assert "Destatis" in sources()["municipalities"] and "Lizenz" in sources()["municipalities"]
    assert "Orphanet" in sources()["prevalences"] and "CC BY 4.0" in sources()["prevalences"]
    augsburg = identicalc.municipality("097610000000")
    assert augsburg is not None and augsburg.name == "Augsburg" and augsburg.state == "09"
    assert identicalc.municipality("000000000000") is None
    huntington = identicalc.disease("ORPHA:399")
    assert huntington is not None and not huntington.synonym
    assert huntington == identicalc.disease("399")
    assert {d.orpha for d in identicalc.diseases() if d.name == "Wilson-Krankheit"} == {"905"}
    names = [m for m in identicalc.municipalities() if m.name == "Neuenkirchen"]
    assert len(names) > 1 and all(m.namesakes == len(names) for m in names)


def test_sex_and_birth() -> None:
    assert (features.sex().key, features.sex().category, features.sex().bits) == (SEX, SEX, 1.0)
    year = features.birth_year("[geb. 1959]")
    assert (year.key, year.category, year.bits, year.evidence) == (
        "birth:year", BIRTH, BITS_YEAR, "[geb. 1959]")
    assert year.source.en == "Assumption: 1 of 85 birth years"  # type: ignore[attr-defined]
    window = features.birth_window("x")
    assert window.key == "birth:window" and window.bits == BITS_AGE_AND_DATE
    assert features.age_and_date("e").key == "age_and_date"
    assert features.aged_90_plus().text.startswith("Alter ab 90")


def test_places() -> None:
    village = Municipality("Weißenstadt", 3_000, "95163", "09", "000000000001")
    f = features.place(village, 3_000_000, "aus Weißenstadt")
    assert f.key == "place:weissenstadt" and f.category == PLACE
    assert math.isclose(f.bits, math.log2(1000)) and f.counted
    assert str(f.description) == "Ort Weißenstadt (3.000 Einwohner)"
    assert "Destatis" in f.source
    shared = Municipality("Neustadt", 25_000, "", "", "", namesakes=4)
    shown = features.place(shared, identicalc.REFERENCE_GERMANY)
    assert str(shown.description) == (
        "Ort Neustadt (25.000 Einwohner, 4 gleichnamige, größte gezählt)")
    assert features.place(shared, 10_000).bits == 0.0  # never below nothing
    flag = features.small_place(village, "Weißenstadt")
    assert flag is not None and flag.key == "small_place:weissenstadt"
    assert features.small_place(shared) is None


def test_rare_diseases() -> None:
    rare = Disease("905", "Wilson-Krankheit", 1e-5, "1-9 / 100 000", "Punktprävalenz, Europa")
    f = features.rare_disease(rare, "Morbus Wilson", counted=False)
    assert f.key == "diagnosis:905" and f.category == DIAGNOSIS and not f.counted
    assert math.isclose(f.bits, -math.log2(1e-5))
    assert str(f.description) == ("Seltene Erkrankung Wilson-Krankheit (ORPHA:905, Prävalenz"
                                  " 1-9 / 100 000, Punktprävalenz, Europa)")
    flag = features.rare_disease_flag(rare, "Morbus Wilson")
    assert flag is not None and flag.key == "rare:905"
    common = Disease("1", "Häufig", 1e-3, "", "Punktprävalenz, Weltweit")
    assert features.rare_disease_flag(common) is None
    assert "0.001" in str(features.rare_disease(common).description)

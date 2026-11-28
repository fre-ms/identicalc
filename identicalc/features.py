# SPDX-FileCopyrightText: 2026 fre.ms
# SPDX-License-Identifier: MIT
"""The features and flags of the quasi-identifiers identicalc knows how to weigh.

Finding them is the caller's part: a program that read "aus Weitnau" in a letter, or the
municipality key in a record, hands over the :class:`~identicalc.data.Municipality`; one that
found a rare disease hands over its :class:`~identicalc.data.Disease`.  What each weighs:

* sex: 1 bit;
* the year of birth or an age: about 6.4 bits, one of ~85 birth years; another 2.6 bits when
  year, age and an exact date stand together and narrow the birthday down;
* a place: log₂ of the reference population over the municipality's (a village of 500 is
  17.4 bits in Germany, a city of 500,000 is 7.4);
* a rare disease: −log₂ of its Orphanet prevalence (1/100,000 ≈ 16.6 bits).
"""

from __future__ import annotations

import math

from identicalc.data import Disease, Municipality, sources
from identicalc.model import (
    BIRTH,
    BITS_AGE_AND_DATE,
    BITS_YEAR,
    DIAGNOSIS,
    PLACE,
    RARE,
    SEX,
    SMALL_MUNICIPALITY,
    Feature,
    Marker,
)
from identicalc.wording import say, thousands

_TRANSLITERATED = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def norm(word: str) -> str:
    """A name as keys hold it: in lower case, umlauts written out."""
    return word.casefold().translate(_TRANSLITERATED)


def sex() -> Feature:
    """The sex, known from the salutation or the prose."""
    return Feature(SEX, SEX, say("Geschlecht (Anrede, Pseudonym)", "Sex (salutation, pseudonym)"),
                   1.0)


def birth_year(evidence: str = "") -> Feature:
    """The year of birth or an age: one of ~85 birth years."""
    return Feature("birth:year", BIRTH, say("Geburtsjahr bzw. Alter", "Year of birth or age"),
                   BITS_YEAR, evidence,
                   say("Annahme: 1 von 85 Jahrgängen", "Assumption: 1 of 85 birth years"))


def birth_window(evidence: str = "") -> Feature:
    """Year of birth and age next to exact dates: together they narrow the birthday down."""
    return Feature("birth:window", BIRTH,
                   say("Geburtsjahr und Alter neben exakten Daten engen den Geburtstag ein",
                       "Year of birth and age next to exact dates narrow down the birthday"),
                   BITS_AGE_AND_DATE, evidence)


def age_and_date(evidence: str = "") -> Marker:
    """The flag for year of birth and age together with exact dates."""
    return Marker("age_and_date",
                  say("Geburtsjahr und Alter zusammen mit exakten Daten im Text: eines davon"
                      " genügt",
                      "Year of birth and age together with exact dates in the text: one of"
                      " them is enough"), evidence)


def aged_90_plus() -> Marker:
    """The flag for an age from 90, a small cohort."""
    return Marker("age_90", say("Alter ab 90: kleine Kohorte, wie bei HIPAA Safe Harbor"
                                " zusammenfassen (90+)",
                                "Age 90 or over: a small cohort, combine it as HIPAA Safe"
                                " Harbor does (90+)"))


def place(m: Municipality, reference: int, evidence: str = "", counted: bool = True) -> Feature:
    """The weight of a place: log₂ of the reference population over the municipality's.
    A name several municipalities carry is weighed by the largest of them, which the caller
    hands over."""
    bits = max(0.0, math.log2(reference / max(m.population, 1)))
    if m.namesakes > 1:
        description = say(f"Ort {m.name} ({thousands(m.population)} Einwohner, {m.namesakes}"
                          " gleichnamige, größte gezählt)",
                          f"Place {m.name} ({thousands(m.population, 'en')} inhabitants,"
                          f" {m.namesakes} of that name, the largest counted)")
    else:
        description = say(f"Ort {m.name} ({thousands(m.population)} Einwohner)",
                          f"Place {m.name} ({thousands(m.population, 'en')} inhabitants)")
    return Feature(f"place:{norm(m.name)}", PLACE, description, bits, evidence,
                   sources()["municipalities"], counted=counted)


def small_place(m: Municipality, evidence: str = "") -> Marker | None:
    """The flag for a municipality under SMALL_MUNICIPALITY inhabitants named in clear (as
    HIPAA Safe Harbor keeps small areas out); None for a larger one."""
    if m.population >= SMALL_MUNICIPALITY:
        return None
    return Marker(f"small_place:{norm(m.name)}",
                  say(f"Ortsname einer Gemeinde unter {thousands(SMALL_MUNICIPALITY)} Einwohnern"
                      f" im Klartext: {m.name}",
                      f"Name of a municipality under {thousands(SMALL_MUNICIPALITY, 'en')}"
                      f" inhabitants in clear: {m.name}"), evidence)


def rare_disease(d: Disease, evidence: str = "", counted: bool = True) -> Feature:
    """The weight of a rare disease: −log₂ of its Orphanet prevalence."""
    bits = -math.log2(max(d.prevalence, 1e-9))
    category = d.prevalence_class or f"{d.prevalence:g}"
    return Feature(f"diagnosis:{d.orpha}", DIAGNOSIS,
                   say(f"Seltene Erkrankung {d.name} (ORPHA:{d.orpha}, Prävalenz {category},"
                       f" {d.source})",
                       f"Rare disease {d.name} (ORPHA:{d.orpha}, prevalence {category},"
                       f" {d.source})"), bits, evidence, sources()["prevalences"],
                   counted=counted)


def rare_disease_flag(d: Disease, evidence: str = "") -> Marker | None:
    """The flag for a named disease at or below the EU threshold of a rare disease (5 in
    10,000); None for a commoner one."""
    if d.prevalence > RARE:
        return None
    return Marker(f"rare:{d.orpha}", say(f"Benannte seltene Erkrankung: {d.name}",
                                         f"Named rare disease: {d.name}"), evidence)

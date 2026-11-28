# SPDX-FileCopyrightText: 2026 fre.ms
# SPDX-License-Identifier: MIT
"""identicalc: how identifiable a person still is from what is known of them.

Every known quasi-identifier (sex, year of birth, a place, a rare disease …) has a frequency
in the population; together they leave λ people who share all of them, and the chance κ
that a match is the right one.  identicalc weighs what a caller found and says how many
people it leaves, in German and in English.  It finds nothing itself: reading a letter or a
record is the caller's part.

    import identicalc
    from identicalc import features

    weitnau = identicalc.municipality("097805745144")  # by its official regional key
    known = [features.sex(), features.birth_year("[geb. 1959]"),
             features.place(weitnau, identicalc.REFERENCE_GERMANY, "aus Weitnau")]
    estimate = identicalc.Estimate(known)
    estimate.lam, estimate.kappa, estimate.light, estimate.as_lines("en")
"""

from __future__ import annotations

__version__ = "0.1.0"

from identicalc.data import Disease, Municipality, disease, diseases, municipalities, municipality
from identicalc.data import sources as data_sources
from identicalc.model import (
    BIRTH,
    DIAGNOSIS,
    GREEN,
    MODEL,
    PLACE,
    RED,
    REFERENCE_GERMANY,
    SEX,
    YELLOW,
    Estimate,
    Feature,
    Marker,
    light_name,
    light_text,
    merge,
)
from identicalc.wording import Wording, in_language, number, say, thousands

__all__ = [
    "BIRTH", "DIAGNOSIS", "GREEN", "MODEL", "PLACE", "RED", "REFERENCE_GERMANY", "SEX", "YELLOW",
    "Disease", "Estimate", "Feature", "Marker", "Municipality", "Wording", "__version__",
    "data_sources", "disease", "diseases", "in_language", "light_name", "light_text", "merge",
    "municipalities", "municipality", "number", "say", "thousands",
]

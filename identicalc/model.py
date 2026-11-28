# SPDX-FileCopyrightText: 2026 fre.ms
# SPDX-License-Identifier: MIT
"""How many people share what is known of a person: the estimate and its parts.

The model follows the k-map idea of disclosure-risk assessment (El Emam; EMA Policy 0070;
Health Canada): every quasi-identifier that is known has a population frequency f, the
expected number of people in the reference population N who share all of them is
λ = N · Π f, and the probability that a match is the right person is
κ = (1 − e^(−λ)) / λ (Rocher, Hendrickx & de Montjoye 2019), which for large groups is
El Emam's 1/k.  Bits (−log₂ f) make the contributions comparable: about 26.3 bits single
one person out of Germany.

Independence between the counted features is assumed, which is optimistic for atypical
combinations, so the result is a band, not a probability: the published thresholds give
the light, λ ≥ 11 (κ ≤ 0.09, the EMA/Health Canada level) green, 5 ≤ λ < 11 (the k = 5 of
German practice guides) yellow, λ < 5 red.  Flags (:class:`Marker`) name what the model
cannot weigh.  Correlated features are not multiplied: of the places and of the diagnoses
only the strongest counts, the others are listed.

This is a synthesis of published parts, not a published standard; every result says so.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from typing import Any

from identicalc import __version__
from identicalc.wording import english, in_language, number, say, thousands

REFERENCE_GERMANY = 83_600_000  # Destatis, 31.12.2024
COHORTS = 85  # birth years with a noticeable share of the population
BITS_YEAR = math.log2(COHORTS)  # ≈ 6.41
BITS_AGE_AND_DATE = 2.6  # age next to an exact letter date: a window of ~59 of 365 days
LAMBDA_RED = 5.0  # below: red (κ > 0.2)
LAMBDA_GREEN = 11.0  # from here: green (κ ≤ 0.09)
SMALL_MUNICIPALITY = 20_000  # Safe-Harbor analogue: smaller places should not stand in clear
RARE = 5 / 10_000  # EU definition of a rare disease

# the categories of features; of the correlated ones (CORRELATED) only the strongest counts
SEX, BIRTH, PLACE, DIAGNOSIS = "sex", "birth", "place", "diagnosis"
CORRELATED = (PLACE, DIAGNOSIS)
GREEN, YELLOW, RED = "green", "yellow", "red"
MODEL = say("k-map-Schätzung (Synthese, kein Standard)",
            "k-map estimate (synthesis, not a standard)")


@dataclass
class Feature:
    """One quasi-identifier that is known, with its weight in bits."""

    key: str  # stable key, the same for the same feature in every document
    category: str  # SEX, BIRTH, PLACE, DIAGNOSIS or one of the caller's own
    description: str  # a Wording where identicalc made it
    bits: float
    evidence: str = ""  # what gave it away, as the caller found it
    source: str = ""  # where its frequency comes from
    counted: bool = True  # False: listed, but not in the sum (a weaker place or diagnosis)


@dataclass
class Marker:
    """A flag without a weight: something the model cannot weigh but a reader must see."""

    key: str
    text: str
    evidence: str = ""


@dataclass
class Estimate:
    """The estimate for one document or one person: features, flags and the reference
    population; λ, κ and the light are derived from them."""

    features: list[Feature] = field(default_factory=list)
    markers: list[Marker] = field(default_factory=list)
    reference: int = REFERENCE_GERMANY
    earlier: int = 0  # earlier documents of the same person merged in
    date_mentions: int = 0  # exact dates found, which count once the person is known

    @property
    def bits(self) -> float:
        """Sum of the counted features' bits."""
        return sum(m.bits for m in self.features if m.counted)

    @property
    def reference_bits(self) -> float:
        """log₂ of the reference population: the bits that single one person out of it."""
        return math.log2(max(self.reference, 2))

    @property
    def lam(self) -> float:
        """λ, the expected number of people in the reference population who share all
        counted features."""
        return float(2.0 ** (self.reference_bits - self.bits))

    @property
    def kappa(self) -> float:
        """κ, the probability that a match is the right person (Rocher 2019); 1/λ for large
        groups, where the exact form only costs precision."""
        lam = self.lam
        if lam <= 0:
            return 1.0
        if lam > 50:
            return 1.0 / lam
        return (1.0 - math.exp(-lam)) / lam

    @property
    def light(self) -> str:
        """The light: RED below λ = 5, YELLOW below 11, GREEN from there."""
        lam = self.lam
        if lam < LAMBDA_RED:
            return RED
        if lam < LAMBDA_GREEN:
            return YELLOW
        return GREEN

    @property
    def dominant(self) -> Feature | None:
        """The counted feature with the most bits, None when nothing is counted."""
        counted = [m for m in self.features if m.counted]
        return max(counted, key=lambda m: m.bits) if counted else None

    def as_dict(self, language: str = "de") -> dict[str, Any]:
        """JSON-ready form with the derived figures, the model's name and identicalc's
        version added; with an English ``language`` the wording is English."""
        def worded(item: Any, *names: str) -> dict[str, Any]:
            d = asdict(item)
            if english(language):
                d.update({n: in_language(getattr(item, n), language) for n in names})
            return d

        return {"features": [worded(m, "description", "source") for m in self.features],
                "markers": [worded(mk, "text") for mk in self.markers],
                "reference": self.reference, "earlier": self.earlier,
                "date_mentions": self.date_mentions, "bits": round(self.bits, 2),
                "reference_bits": round(self.reference_bits, 2), "lambda": round(self.lam, 3),
                "kappa": round(self.kappa, 4), "light": self.light,
                "model": in_language(MODEL, language), "identicalc": __version__}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Estimate:
        """The inverse of :meth:`as_dict`; the derived figures are computed again, not read."""
        return cls(features=[Feature(**_known(Feature, m)) for m in d.get("features", [])],
                   markers=[Marker(**_known(Marker, mk)) for mk in d.get("markers", [])],
                   reference=int(d.get("reference", REFERENCE_GERMANY)),
                   earlier=int(d.get("earlier", 0)),
                   date_mentions=int(d.get("date_mentions", 0)))

    def short(self, language: str = "de") -> str:
        """One line with λ, κ and the light."""
        light = light_name(self.light, language).upper()
        people = "similar people" if english(language) else "gleichartige Personen"
        return f"λ ≈ {number(self.lam, language)} {people}, κ ≈ {self.kappa:.2f} → {light}"

    def as_lines(self, language: str = "de") -> list[str]:
        """Lines for a report: the estimate, the contributions, the flags."""
        return [*self._head_lines(language), *self._weight_lines(language)]

    def _head_lines(self, language: str) -> list[str]:
        """The estimate with its figures, the reference and the earlier documents."""
        if english(language):
            earlier = (f"; with {self.earlier} earlier document(s) of this patient"
                       if self.earlier else "")
            return ["Residual risk (estimate, synthesis after El Emam/EMA/Rocher, not a"
                    " standard): " + self.short(language),
                    f"  Reference {thousands(self.reference, 'en')} people ="
                    f" {self.reference_bits:.1f} bits; remaining features {self.bits:.1f} bits"
                    + earlier]
        earlier = (f"; mit {self.earlier} früheren Dokument(en) dieses Patienten"
                   if self.earlier else "")
        return ["Restrisiko (Schätzung, Synthese nach El Emam/EMA/Rocher, kein Standard): "
                + self.short(language),
                f"  Referenz {thousands(self.reference)} Personen = {self.reference_bits:.1f} Bit;"
                f" verbliebene Merkmale {self.bits:.1f} Bit" + earlier]

    def _weight_lines(self, language: str) -> list[str]:
        """One line per feature (counted first, heaviest first), the flags, the dates."""
        en = english(language)
        unit, not_counted = (" bits", " (not counted)") if en else (" Bit", " (nicht gezählt)")
        lines = [f"  {'•' if m.counted else '◦'} {in_language(m.description, language)}:"
                 f" {m.bits:.1f}{unit}" + ("" if m.counted else not_counted)
                 for m in sorted(self.features, key=lambda m: (-m.counted, -m.bits))]
        lines += [f"  ! {in_language(mk.text, language)}"
                  + (f" [{mk.evidence}]" if mk.evidence else "") for mk in self.markers]
        if self.date_mentions:
            lines.append(f"  {self.date_mentions} exact date(s) in the text (they count only"
                         " once the attacker knows the patient)" if en else
                         f"  {self.date_mentions} exakte Datumsangabe(n) im Text (zählen erst,"
                         " wenn der Angreifer den Patienten kennt)")
        return lines


def _known(cls: type, stored: dict[str, Any]) -> dict[str, Any]:
    """The entries of a stored mapping that are fields of the dataclass ``cls``."""
    names = cls.__dataclass_fields__  # type: ignore[attr-defined]
    return {k: v for k, v in stored.items() if k in names}


_LIGHT_NAMES = {GREEN: say("gruen", "green"), YELLOW: say("gelb", "yellow"),
                RED: say("rot", "red")}


def light_name(light: str, language: str = "de") -> str:
    """The name of a light in the language."""
    return in_language(_LIGHT_NAMES.get(light, light), language)


def light_text(light: str, language: str = "de") -> str:
    """The threshold a light stands for."""
    if english(language):
        return {GREEN: f"λ ≥ {LAMBDA_GREEN:.0f} (κ ≤ 0.09, EMA level)",
                YELLOW: f"{LAMBDA_RED:.0f} ≤ λ < {LAMBDA_GREEN:.0f} (k = 5 of the practice"
                        " guides)",
                RED: f"λ < {LAMBDA_RED:.0f} (κ > 0.2)"}[light]
    return {GREEN: f"λ ≥ {LAMBDA_GREEN:.0f} (κ ≤ 0,09, EMA-Niveau)",
            YELLOW: f"{LAMBDA_RED:.0f} ≤ λ < {LAMBDA_GREEN:.0f} (k = 5 der Praxisleitfäden)",
            RED: f"λ < {LAMBDA_RED:.0f} (κ > 0,2)"}[light]


def _adopt_strongest(target: dict[str, Feature], features: Iterable[Feature]) -> None:
    """Merge features into ``target`` by key, keeping the highest weight and counting every
    one again; which place or diagnosis counts is decided afterwards over the whole set."""
    for m in features:
        old = target.get(m.key)
        if old is None or m.bits > old.bits:
            target[m.key] = Feature(**{**asdict(m), "counted": True})


def count_only_strongest(features: list[Feature]) -> None:
    """Leave only the strongest place and the strongest diagnosis counted, because
    correlated features must not be multiplied."""
    for category in CORRELATED:
        group = sorted((m for m in features if m.category == category), key=lambda m: -m.bits)
        for m in group[1:]:
            m.counted = False


def merge(estimates: Iterable[Estimate], earlier: Iterable[Feature] = (),
          earlier_count: int = 0) -> Estimate:
    """All documents of one person together: every key once with its highest weight, then
    again only the strongest place and the strongest diagnosis counted.  ``earlier`` are the
    features of documents released before, ``earlier_count`` how many there were."""
    features: dict[str, Feature] = {}
    markers: dict[str, Marker] = {}
    reference = REFERENCE_GERMANY
    dates = 0
    for e in list(estimates):
        reference = min(reference, e.reference)
        dates += e.date_mentions
        _adopt_strongest(features, e.features)
        for mk in e.markers:
            markers.setdefault(mk.key, mk)
    _adopt_strongest(features, earlier)
    count_only_strongest(list(features.values()))
    return Estimate(features=list(features.values()), markers=list(markers.values()),
                    reference=reference, earlier=earlier_count, date_mentions=dates)

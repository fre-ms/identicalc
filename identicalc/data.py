# SPDX-FileCopyrightText: 2026 fre.ms
# SPDX-License-Identifier: MIT
"""The population frequencies a feature is weighed by, shipped with identicalc.

* ``municipalities_de.csv.gz``: every German municipality with its population, from the
  municipality directory of the Federal Statistical Office (Destatis, Gemeindeverzeichnis
  GV-ISys; Datenlizenz Deutschland – Namensnennung – 2.0), built by
  ``tools/municipalities_destatis.py``;
* ``orphanet_prevalence_de.csv.gz``: rare diseases with their German names and synonyms and
  an estimate of their prevalence (Orphanet; CC BY 4.0), built by
  ``tools/orphanet_prevalence.py``.

The first line of each file names its source and the state of the data; :func:`sources`
returns them, so that a result can say what it was computed from.
"""

from __future__ import annotations

import csv
import gzip
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
MUNICIPALITIES = DATA / "municipalities_de.csv.gz"
PREVALENCES = DATA / "orphanet_prevalence_de.csv.gz"


@dataclass(frozen=True)
class Municipality:
    """One municipality of the Destatis directory, with the population that sets its
    weight."""

    name: str
    population: int
    postcode: str
    state: str  # the two digits of the federal state
    ars: str  # the official regional key (Amtlicher Regionalschlüssel)
    namesakes: int = 1  # how many municipalities carry the name


@dataclass(frozen=True)
class Disease:
    """One name of a rare disease in Orphanet's table: its ORPHAcode, the name (or a
    synonym), the prevalence as a fraction, Orphanet's class of it and which estimate it is
    (kind and area, in Orphanet's German wording)."""

    orpha: str
    name: str
    prevalence: float
    prevalence_class: str
    source: str
    synonym: bool = False


def _read(path: Path) -> tuple[str, list[dict[str, str]]]:
    """The source line of a data file and its rows."""
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        source = f.readline().lstrip("# ").strip()
        return source, list(csv.DictReader(f))


@cache
def _municipalities() -> tuple[str, tuple[Municipality, ...]]:
    source, rows = _read(MUNICIPALITIES)
    per_name: dict[str, int] = {}
    for row in rows:
        per_name[row["name"]] = per_name.get(row["name"], 0) + 1
    return source, tuple(Municipality(row["name"], int(row["population"]), row["postcode"],
                                      row["state"], row["ars"], per_name[row["name"]])
                         for row in rows)


@cache
def _diseases() -> tuple[str, tuple[Disease, ...]]:
    source, rows = _read(PREVALENCES)
    return source, tuple(Disease(row["orpha"], row["term"], float(row["prevalence"]),
                                 row["class"], row["source"], row["kind"] == "synonym")
                         for row in rows)


def municipalities() -> tuple[Municipality, ...]:
    """Every municipality, ordered by name and, within a name, by size."""
    return _municipalities()[1]


def diseases() -> tuple[Disease, ...]:
    """Every name and synonym of every rare disease with a prevalence estimate."""
    return _diseases()[1]


@cache
def _by_ars() -> dict[str, Municipality]:
    return {m.ars: m for m in municipalities()}


@cache
def _by_orpha() -> dict[str, Disease]:
    found: dict[str, Disease] = {}
    for d in diseases():
        if not d.synonym:
            found.setdefault(d.orpha, d)
    return found


def municipality(ars: str) -> Municipality | None:
    """The municipality of an official regional key, None for a key not in the data."""
    return _by_ars().get(ars)


def disease(orpha: str) -> Disease | None:
    """A rare disease under its name, by ORPHAcode; None for a code without an estimate."""
    return _by_orpha().get(orpha.removeprefix("ORPHA:"))


def sources() -> dict[str, str]:
    """The source line of each data file: who published it, its state, its licence."""
    return {"municipalities": _municipalities()[0], "prevalences": _diseases()[0]}

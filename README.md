<!-- SPDX-FileCopyrightText: 2026 fre.ms -->
<!-- SPDX-License-Identifier: MIT -->

# identicalc

*identifiability calculator*: how identifiable a person still is from what is known of them.

A letter, a record or a data export can name no one and still single a person out: a woman
born in 1959 who lives in a village of 500 people is, in Germany, one of very few. identicalc
weighs such details (quasi-identifiers) by how often they occur in the population and says how
many people share all of them. It is a library with no dependencies beyond the Python standard
library, written for [PseudonyMed](https://github.com/fre-ms/PseudonyMed) and usable by any
program that knows what a document or record still reveals.

identicalc **finds nothing itself**. Reading a letter, a FHIR resource or a table and saying
"there is a place, it is this municipality" is the caller's part; identicalc takes the
municipality, the rare disease, the year of birth, and weighs them.

## The model

It follows the k-map idea of disclosure-risk assessment (El Emam; EMA Policy 0070; Health
Canada). Every known quasi-identifier has a population frequency *f*. The expected number of
people in the reference population *N* who share all of them is

λ = N · Π f,

and the probability that a match is the right person is κ = (1 − e^(−λ)) / λ (Rocher, Hendrickx
& de Montjoye 2019), which for large groups is El Emam's 1/k. Contributions are counted in bits
(−log₂ f): about 26.3 bits single one person out of Germany's 83.6 million.

| Quasi-identifier | Weight |
|---|---|
| sex | 1 bit |
| year of birth or age | log₂ 85 ≈ 6.4 bits (one of about 85 birth years) |
| year of birth, age and an exact date together | another 2.6 bits (the birthday narrowed to about 59 days) |
| a place | log₂ (N / inhabitants of the municipality): a village of 500 is 17.4 bits, a city of 500,000 is 7.4 |
| a rare disease | −log₂ of its Orphanet prevalence: 1 in 100,000 is 16.6 bits |

Places and diagnoses correlate, so only the strongest of each counts; the others are listed.
Independence between the counted features is assumed, which is optimistic for unusual
combinations; the result is therefore a band rather than a probability:

| Light | λ | Meaning |
|---|---|---|
| green | λ ≥ 11 | κ ≤ 0.09, the level of EMA Policy 0070 and Health Canada |
| yellow | 5 ≤ λ < 11 | the k = 5 of German practice guides |
| red | λ < 5 | κ > 0.2 |

Flags name what the model cannot weigh: an age from 90, a small municipality named in clear, a
named rare disease, and whatever the caller adds (PseudonyMed adds occupations, family details
and dated events).

**This is a synthesis of published parts, not a published standard.** Every result says so, and
it is no proof of anonymity: data that a person can be identified from with means reasonably
likely to be used stay personal data.

## Use

```python
import identicalc
from identicalc import features

weitnau = identicalc.municipality("097805745144")   # by its official regional key (ARS)
known = [features.sex(),
         features.birth_year("[geb. 1959]"),
         features.place(weitnau, identicalc.REFERENCE_GERMANY, evidence="aus Weitnau")]
estimate = identicalc.Estimate(known)

estimate.lam, estimate.kappa, estimate.light       # about 30 people, 0.03, "green"
print("\n".join(estimate.as_lines("en")))          # or "de"
estimate.as_dict("en")                              # JSON-ready, with identicalc's version
```

Everything identicalc writes comes in German and English: a description is a `Wording`, a
string whose value is German with the English form in `.en`; `as_lines`, `short` and `as_dict`
take the language. `merge` joins the estimates of several documents of one person, together
with features of documents released earlier, keeping per key the highest weight.

A rare disease comes by its ORPHAcode (`identicalc.disease("ORPHA:399")`), a municipality by
its official regional key; `identicalc.municipalities()` and `identicalc.diseases()` list
every name and synonym, for a caller that searches text for them.

## Data

| File | Source | Licence |
|---|---|---|
| `identicalc/data/municipalities_de.csv.gz` | Statistisches Bundesamt (Destatis), Gemeindeverzeichnis GV-ISys | Datenlizenz Deutschland – Namensnennung – 2.0 |
| `identicalc/data/orphanet_prevalence_de.csv.gz` | Orphanet, epidemiology and nomenclature in German ([orphadata.com](https://www.orphadata.com/)) | CC BY 4.0 |

The first line of each file names its source and the state of the data;
`identicalc.data_sources()` returns them. `tools/municipalities_destatis.py` and
`tools/orphanet_prevalence.py` build the files again from the publishers' downloads.

## Development

```sh
uv sync --dev
uv run pytest
uv run ruff check .
uv run mypy
```

The name was checked before it was chosen: [docs/name-search-2026-11-28.md](docs/name-search-2026-11-28.md).

## Licence

MIT, see [LICENSE](LICENSE). The data keep their own licences (above).

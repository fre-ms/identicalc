# SPDX-FileCopyrightText: 2026 fre.ms
# SPDX-License-Identifier: MIT
"""Texts in German and English, and numbers as each of the two languages writes them.

identicalc explains what it finds (a feature, a flag, the lines of a report) in both
languages: :func:`say` returns a :class:`Wording`, a ``str`` whose value is the German text
with the English form in ``en``.  It prints, compares, joins and stores as German, and
:func:`in_language` picks the form a reader wants.
"""

from __future__ import annotations


class Wording(str):
    """A German text with its English form in ``en``."""

    en: str

    def __new__(cls, de: str, en: str) -> Wording:
        text = super().__new__(cls, de)
        text.en = en
        return text

    def __getnewargs__(self) -> tuple[str, str]:  # type: ignore[override]  # copies keep en
        return str(self), self.en


def say(de: str, en: str) -> Wording:
    """The text ``de`` with its English form ``en``."""
    return Wording(de, en)


def english(language: str) -> bool:
    """Whether a language code asks for English ("en", "en_GB" …)."""
    return language.lower().startswith("en")


def in_language(text: object, language: str) -> str:
    """The text in the language: its English form where it has one and English is asked
    for, else the text as it is."""
    if english(language):
        en = getattr(text, "en", None)
        if isinstance(en, str):
            return en
    return str(text)


def thousands(n: int, language: str = "de") -> str:
    """A whole number with thousands separators: dots in German, commas in English."""
    return f"{n:,}" if english(language) else f"{n:,}".replace(",", ".")


def number(x: float, language: str = "de") -> str:
    """A number of people for display: whole from 10 on (with separators from 100), else
    with one or three decimals."""
    if x >= 100:
        return thousands(round(x), language)
    if x >= 10:
        return f"{x:.0f}"
    return f"{x:.1f}" if x >= 0.1 else f"{x:.3f}"

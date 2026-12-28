"""Dimensions et localisation (Sprint 7)."""

from __future__ import annotations

import re

from dalal_jamm.reports.normalize import normalize

_NUMBER = r"\d+(?:[.,]\d+)?"
_MULTI_DIMENSION = re.compile(
    rf"(?P<first>{_NUMBER})\s*(?:x|×|\*)\s*(?P<second>{_NUMBER})"
    rf"(?:\s*(?:x|×|\*)\s*(?P<third>{_NUMBER}))?\s*(?P<unit>mm|cm)\b",
    re.IGNORECASE,
)
_SINGLE_DIMENSION = re.compile(rf"(?P<value>{_NUMBER})\s*(?P<unit>mm|cm)\b", re.IGNORECASE)
_HOUR = re.compile(r"\b(?P<hour>\d{1,2})\s*h(?:eures?)?\b")
_DISTANCE = re.compile(
    rf"\b(?P<value>{_NUMBER})\s*(?P<unit>cm|mm)\s+(?:du|au)\s+mamelon\b",
    re.IGNORECASE,
)
_MAMELON_REFERENCE = re.compile(r"^\s+(?:du|au)\s+mamelon\b", re.IGNORECASE)

_QUADRANTS = (
    ("QSE", re.compile(r"\bqse\b|\bquadrant\s+supero[\s-]?externe\b|\bsupero[\s-]?externe\b")),
    ("QIE", re.compile(r"\bqie\b|\bquadrant\s+infero[\s-]?externe\b|\binfero[\s-]?externe\b")),
    ("QSI", re.compile(r"\bqsi\b|\bquadrant\s+supero[\s-]?interne\b|\bsupero[\s-]?interne\b")),
    ("QII", re.compile(r"\bqii\b|\bquadrant\s+infero[\s-]?interne\b|\binfero[\s-]?interne\b")),
)


def _float(value: str) -> float:
    return float(value.replace(",", "."))


def _dimension(raw: str, values: list[str], unit: str) -> dict:
    unit = unit.lower()
    factor = 10.0 if unit == "cm" else 1.0
    dimensions = [_float(value) * factor for value in values]
    return {
        "brut": raw.strip(),
        "longueur_mm": dimensions[0],
        "largeur_mm": dimensions[1] if len(dimensions) > 1 else None,
        "profondeur_mm": dimensions[2] if len(dimensions) > 2 else None,
        "unite_source": unit,
    }


def extract_dimensions(text: str) -> list[dict]:
    """Retourne les dimensions explicites, converties en mm et avec leur forme originale."""
    if not text:
        return []

    dimensions: list[dict] = []
    covered: list[tuple[int, int]] = []
    for match in _MULTI_DIMENSION.finditer(text):
        values = [match.group("first"), match.group("second")]
        if match.group("third") is not None:
            values.append(match.group("third"))
        dimensions.append(_dimension(match.group(0), values, match.group("unit")))
        covered.append(match.span())

    for match in _SINGLE_DIMENSION.finditer(text):
        if any(start <= match.start() < end for start, end in covered):
            continue
        if _MAMELON_REFERENCE.search(text[match.end() :]):
            continue
        dimensions.append(
            _dimension(match.group(0), [match.group("value")], match.group("unit"))
        )

    return dimensions


def extract_location(text: str) -> dict:
    """Retourne le quadrant, l'heure et la distance au mamelon lorsqu'ils sont explicitement écrits."""
    normalized = normalize(text or "")

    quadrant = next((name for name, pattern in _QUADRANTS if pattern.search(normalized)), None)

    hour = None
    for match in _HOUR.finditer(normalized):
        value = int(match.group("hour"))
        if 1 <= value <= 12:
            hour = f"{value}h"
            break

    distance_match = _DISTANCE.search(normalized)
    distance_cm = None
    if distance_match is not None:
        distance_cm = _float(distance_match.group("value"))
        if distance_match.group("unit").lower() == "mm":
            distance_cm /= 10.0

    return {
        "quadrant": quadrant,
        "heure": hour,
        "distance_mamelon_cm": distance_cm,
    }

"""Signes radiologiques à 3 états + phrase source (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.negation import extract_sign_state
from dalal_jamm.reports.sections import fold

SIGNS: dict[str, list[str]] = {
    "masse": ["masse"],
    "calcification": ["calcification"],
    "distorsion": ["distorsion"],
    "asymetrie": ["asymetrie"],
    "adenopathie": ["adenopathie"],
    "retraction": ["retraction"],
}

_SIDES = {
    "sein_droit": "droit",
    "sein_gauche": "gauche",
}


def _find_evidence(text: str, terms: list[str]) -> str | None:
    """Retourne la phrase (portion entre points/retours) contenant le terme."""
    if not text:
        return None
    folded = fold(text)
    parts = re.split(r"[.\n]+", text)
    folded_parts = re.split(r"[.\n]+", folded)

    for term in terms:
        ft = fold(term)
        for orig, fp in zip(parts, folded_parts):
            if ft in fp and orig.strip():
                return orig.strip()

    if any(fold(t) == "adenopathie" for t in terms):
        for orig, fp in zip(parts, folded_parts):
            if "ganglionnaire" in fp and orig.strip():
                return orig.strip()

    return None


def extract_signs(sections: dict[str, str]) -> dict:
    """Pour chaque signe et chaque côté : valeur (1/0/None) et colonne evidence_<signe>_<côté>.

    Ticket : S6-MA-1
    """
    result: dict[str, int | str | None] = {}
    for section_key, side_label in _SIDES.items():
        section_text = sections.get(section_key, "")
        for sign, terms in SIGNS.items():
            state = extract_sign_state(section_text, terms) if section_text else None
            evidence = _find_evidence(section_text, terms) if state is not None else None
            result[f"{sign}_{side_label}"] = state
            result[f"evidence_{sign}_{side_label}"] = evidence
    return result

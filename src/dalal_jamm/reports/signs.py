"""Signes radiologiques à 3 états + phrase source (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.negation import extract_sign_state
from dalal_jamm.reports.normalize import normalize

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
_BILATERAL = re.compile(r"\b(?:bilateral(?:e|es|aux)?|des deux seins|les deux seins)\b")
_GLOBAL_SECTIONS = {"entete", "densite", "conclusion", "echo"}


def _sentences(text: str) -> list[str]:
    """Découpe un texte en phrases en conservant la ponctuation et le texte original."""
    return [
        part.strip()
        for part in re.split(r"(?<=[.!?;])(?:\s+|\n+)|\n+", text)
        if part.strip()
    ]


def _find_evidence(text: str, terms: list[str]) -> str | None:
    """Retourne la phrase originale (ponctuation conservée) contenant le terme."""
    if not text:
        return None
    norm_terms = [normalize(term) for term in terms]
    sentences = _sentences(text)
    for sentence in sentences:
        normalized = normalize(sentence)
        if any(term in normalized for term in norm_terms):
            return sentence

    if any(term == "adenopathie" for term in norm_terms):
        for sentence in sentences:
            if "ganglionnaire" in normalize(sentence):
                return sentence
    return None


def _bilateral_sentences(sections: dict[str, str], terms: list[str]) -> list[str]:
    """Phrases de conclusion/rapport qui attribuent explicitement le signe aux deux seins."""
    found: list[str] = []
    for key, value in sections.items():
        if key in _SIDES or key not in _GLOBAL_SECTIONS or not value:
            continue
        for sentence in _sentences(value):
            if not _BILATERAL.search(normalize(sentence)):
                continue
            if extract_sign_state(sentence, terms) is not None:
                found.append(sentence)
    return found


def extract_signs(sections: dict[str, str]) -> dict:
    """Pour chaque signe et chaque côté : valeur (1/0/None) et colonne evidence_<signe>_<côté>.

    Ticket : S6-MA-1
    """
    result: dict[str, int | str | None] = {}
    for sign, terms in SIGNS.items():
        bilateral_sentences = _bilateral_sentences(sections, terms)
        for section_key, side_label in _SIDES.items():
            section_text = sections.get(section_key, "")
            state = extract_sign_state(section_text, terms) if section_text else None
            evidence_text = section_text

            if state is None and bilateral_sentences:
                bilateral_text = " ".join(bilateral_sentences)
                bilateral_state = extract_sign_state(bilateral_text, terms)
                if bilateral_state is not None:
                    state = bilateral_state
                    evidence_text = bilateral_text

            evidence = _find_evidence(evidence_text, terms) if state is not None else None
            result[f"{sign}_{side_label}"] = state
            result[f"evidence_{sign}_{side_label}"] = evidence
    return result

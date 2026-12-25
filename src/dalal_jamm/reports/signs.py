"""Signes radiologiques à 3 états + phrase source (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.negation import extract_sign_state
from dalal_jamm.reports.normalize import normalize

SIGNS = ("masse", "calcification", "distorsion", "asymetrie", "adenopathie", "retraction")
_ALIASES = {
    "masse": ("masse", "nodule"),
    "calcification": ("calcification", "microcalcification"),
    "distorsion": ("distorsion",),
    "asymetrie": ("asymetrie",),
    "adenopathie": ("adenopathie", "ganglion", "aire ganglionnaire"),
    "retraction": ("retraction", "retrait"),
}
_BILATERAL = re.compile(r"\b(?:bilateral(?:e|es|aux)?|des deux seins|les deux seins)\b")


def _bilateral_sentences(sections: dict[str, str], sign: str) -> list[str]:
    aliases = _ALIASES[sign]
    sentences: list[str] = []
    for key, value in sections.items():
        if key not in {"entete", "densite", "conclusion", "echo"} or not value:
            continue
        for sentence in re.split(r"(?<=[.!?;])\s+|\n", value):
            normalized = normalize(sentence)
            has_sign = any(
                re.search(rf"\b{re.escape(alias)}\b", normalized) for alias in aliases
            )
            if has_sign and _BILATERAL.search(normalized):
                sentences.append(sentence.strip())
    return sentences


def _evidence(text: str, sign: str) -> str:
    if not text:
        return ""
    aliases = _ALIASES[sign]
    normalized = normalize(text)
    for line in text.splitlines():
        line_norm = normalize(line)
        if any(re.search(rf"\b{re.escape(alias)}", line_norm) for alias in aliases):
            return line.strip()
    if any(alias in normalized for alias in aliases):
        return text.strip()
    return ""


def extract_signs(sections: dict[str, str]) -> dict:
    """Pour chaque signe et chaque côté : valeur (1/0/None) et colonne evidence_<signe>_<côté>.

    Ticket : S6-MA-1
    """
    result: dict[str, int | str | None] = {}
    side_sections = {
        "droit": sections.get("sein_droit", ""),
        "gauche": sections.get("sein_gauche", ""),
    }

    for sign in SIGNS:
        bilateral_sentences = _bilateral_sentences(sections, sign)
        for side, side_text in side_sections.items():
            text = side_text
            state = extract_sign_state(normalize(text), [sign])
            if state is None and bilateral_sentences:
                bilateral_state = extract_sign_state(
                    normalize(" ".join(bilateral_sentences)), [sign]
                )
                if bilateral_state is not None:
                    state = bilateral_state
                    text = " ".join(bilateral_sentences)
            result[f"{sign}_{side}"] = state
            evidence = _evidence(text, sign) if state is not None else ""
            result[f"evidence_{sign}_{side}"] = evidence

    return result

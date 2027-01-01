"""Conclusion et recommandation (Sprint 7)."""

from __future__ import annotations

import re

from dalal_jamm.reports.normalize import normalize

_CONCLUSION_HEADER = re.compile(r"\bconclusion\s*:")

_RECO_KEYWORDS = re.compile(
    r"\b(?:surveillance|controle|biopsie|interet|necessite|"
    r"a\s+confronter|preconise|recommand|cytoponction|"
    r"exerese|irm\s+de\s+controle|echographie\s+de\s+controle)\b"
)


def extract_conclusion(text_original: str) -> tuple[str | None, str | None]:
    """Retourne (conclusion, recommandation) en TEXTE ORIGINAL (accents, casse). La recommandation est
    une sous-partie de la conclusion, sans la modifier.

    Ticket : S7-MA-1
    """
    m = _CONCLUSION_HEADER.search(normalize(text_original))
    if not m:
        return (None, None)

    conclusion = text_original[m.end() :].strip()
    if not conclusion:
        return (None, None)

    sentences = re.split(r"(?<=\.)\s+|\n+", conclusion)

    reco_parts: list[str] = []
    for sentence in sentences:
        s = sentence.strip()
        if not s:
            continue
        if _RECO_KEYWORDS.search(normalize(s)):
            reco_parts.append(s.rstrip("."))

    recommendation = ". ".join(reco_parts) if reco_parts else None

    return (conclusion, recommendation)

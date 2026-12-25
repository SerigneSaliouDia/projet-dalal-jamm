"""Portée de la négation (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.normalize import normalize

_ALIASES = {
    "masse": ("masse", "nodule"),
    "calcification": (
        "calcification",
        "calcifications",
        "microcalcification",
        "microcalcifications",
    ),
    "distorsion": ("distorsion architecturale", "distorsion"),
    "asymetrie": ("asymetrie",),
    "adenopathie": (
        "adenopathie",
        "ganglion",
        "ganglionnaire",
        "aire ganglionnaire",
        "aires ganglionnaires",
    ),
    "retraction": ("retraction", "retraction mamelonnaire"),
}

_NEGATION_PREFIXES = (
    r"\b(?:absence|pas|sans|aucune|aucun|non)\b",
)
_PRESENCE_PATTERNS = (
    r"\bpresence\s+d['euiun]*",
    r"\bmise\s+en\s+evidence\s+d['euiun]*",
    r"\bavec\s+(?:presence|de)\b",
)
_QUALIFIERS = (
    "suspecte",
    "suspect",
    "evidente",
    "evident",
    "vasculaire",
)


def _aliases_for(term: str) -> tuple[str, ...]:
    canonical = normalize(term).strip()
    return _ALIASES.get(canonical, (canonical,))


def _term_pattern(term: str) -> re.Pattern[str]:
    aliases = sorted(_aliases_for(term), key=len, reverse=True)
    return re.compile(r"\b(?:%s)\b" % "|".join(re.escape(alias) for alias in aliases))


def _is_in_negative_scope(text: str, term_match: re.Match[str]) -> tuple[bool, str | None]:
    start = max(0, term_match.start() - 100)
    prefix = text[start : term_match.start()]
    negative_match = None
    for match in re.finditer("|".join(_NEGATION_PREFIXES), prefix):
        negative_match = match
    if negative_match is None:
        if "libres" in text[max(term_match.start(), 0) : term_match.end() + 20]:
            return True, None
        return False, None

    segment_end = term_match.end()
    while segment_end < len(text) and text[segment_end] not in ".;?!\n":
        segment_end += 1
    segment = text[term_match.start():segment_end]
    for qualifier in _QUALIFIERS:
        if qualifier in segment:
            return True, "qualified"
    return True, None


def _has_explicit_presence(text: str, term_match: re.Match[str]) -> bool:
    start = max(0, term_match.start() - 80)
    prefix = text[start : term_match.start()]
    if re.search(r"\bpresence\b", prefix):
        return True
    if any(re.search(pattern, prefix) for pattern in _PRESENCE_PATTERNS):
        return True

    positive_tail = text[term_match.start() : min(len(text), term_match.end() + 60)]
    positive_words = (
        "focale",
        "spiculee",
        "suspecte",
        "visible",
        "palpable",
        "presente",
        "associee",
        "associees",
        "predominant",
        "predominante",
    )
    return any(re.search(rf"\b{word}\b", positive_tail) for word in positive_words)


def extract_sign_state(text_norm: str, terms: list[str]) -> int | None:
    """1 = signe présent ; 0 = absence explicitement écrite ; None = non mentionné. Gère les négations
    en liste ('pas de A, de B ou d'C') et les propositions ('présence de A, sans B').

    Ticket : S6-SA-1
    """
    text = normalize(text_norm)
    if not text:
        return None

    if len(terms) != 1:
        for term in terms:
            state = extract_sign_state(text_norm, [term])
            if state is not None:
                return state
        return None

    term = terms[0]
    pattern = _term_pattern(term)
    matches = list(pattern.finditer(text))
    if not matches:
        return None

    has_presence = False
    for match in matches:
        if term == "adenopathie":
            local = text[max(0, match.start() - 35) : match.end() + 35]
            if re.search(r"\b(?:libres?|non\s+palpables?|absentes?|sans)\b", local):
                return 0

        negative, qualifier = _is_in_negative_scope(text, match)
        if negative:
            if qualifier == "qualified":
                continue
            return 0
        if _has_explicit_presence(text, match):
            has_presence = True

    return 1 if has_presence else None

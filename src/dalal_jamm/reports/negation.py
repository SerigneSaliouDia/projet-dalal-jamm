"""Portée de la négation (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.sections import fold

_NEGATION = re.compile(r"\b(absence|pas|sans)\b")
_PRESENCE = re.compile(r"\b(presence|mise\s+en\s+evidence)\b")
_QUALIFIER = re.compile(r"\b(suspecte?|evidente?|vasculaires?)\b")
_GANGLION_LIBRE = re.compile(r"\baires?\s+ganglionnaires?\s*:?\s*libres?\b")
_CLAUSE_BREAK = re.compile(r"[.;]")


def extract_sign_state(text_norm: str, terms: list[str]) -> int | None:
    """1 = signe présent ; 0 = absence explicitement écrite ; None = non mentionné. Gère les négations
    en liste ('pas de A, de B ou d'C') et les propositions ('présence de A, sans B').

    Ticket : S6-SA-1
    """
    folded = fold(text_norm)

    match_pos = None
    match_len = 0
    for term in terms:
        ft = fold(term)
        pos = folded.find(ft)
        if pos >= 0 and (match_pos is None or pos < match_pos):
            match_pos = pos
            match_len = len(ft)

    if match_pos is None:
        if any(fold(t) == "adenopathie" for t in terms) and _GANGLION_LIBRE.search(folded):
            return 0
        return None

    after = folded[match_pos + match_len : match_pos + match_len + 30]

    clause_breaks = list(_CLAUSE_BREAK.finditer(folded[:match_pos]))
    clause_start = clause_breaks[-1].end() if clause_breaks else 0
    clause_before = folded[clause_start:match_pos]

    neg_matches = list(_NEGATION.finditer(clause_before))
    pres_matches = list(_PRESENCE.finditer(clause_before))

    last_neg = neg_matches[-1] if neg_matches else None
    last_pres = pres_matches[-1] if pres_matches else None

    if last_neg and (not last_pres or last_neg.start() > last_pres.start()):
        if _QUALIFIER.search(after):
            return None
        return 0

    return 1

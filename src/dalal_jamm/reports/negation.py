"""Portée de la négation (Sprint 6)."""

from __future__ import annotations

import re

from dalal_jamm.reports.normalize import normalize

_ALIASES: dict[str, tuple[str, ...]] = {
    "masse": ("masse", "masses", "nodule", "nodules"),
    "calcification": (
        "calcification",
        "calcifications",
        "microcalcification",
        "microcalcifications",
    ),
    "distorsion": ("distorsion", "distorsions", "distorsion architecturale"),
    "asymetrie": ("asymetrie", "asymetries"),
    "adenopathie": (
        "adenopathie",
        "adenopathies",
        "ganglion",
        "ganglions",
        "ganglionnaire",
        "ganglionnaires",
        "aire ganglionnaire",
        "aires ganglionnaires",
    ),
    "retraction": (
        "retraction",
        "retractions",
        "retraction mamelonnaire",
        "retractions mamelonnaires",
    ),
}

# Frontières fortes : on ne fait jamais traverser une négation par une nouvelle phrase.
_REPORT_BOUNDARY = re.compile(r"[.;:!?\n]")
# Connecteurs adversatifs : la proposition suivante a sa propre polarité.
_CONTRAST = re.compile(
    r"\b(?:mais|cependant|toutefois|neanmoins|en\s+revanche|par\s+contre|"
    r"alors\s+que|tandis\s+que)\b"
)
# Marqueurs de présence : ils réinitialisent la portée d'une négation antérieure.
_POSITIVE_MARKER = re.compile(
    r"\b(?:presence|presente?s?|avec|on\s+note|il\s+existe|"
    r"mise\s+en\s+evidence|retrouvee?s?|objectivee?s?)\b"
)
# « et » / « ou » ne relient une liste niée que s'ils sont suivis d'un coordonnant
# de liste (« et de … », « ou d'… »). Sinon ils ouvrent une nouvelle proposition.
_CLAUSE_CONJUNCTION = re.compile(
    r"\b(?:et|ou)\b(?!\s+(?:de|d['’]|du|des|la|le|les|l['’]))"
)

_NEGATION_CUE = re.compile(r"\b(?:absence|pas|sans|aucune?|ni|non)\b")
_POST_NEGATION = re.compile(
    r"\b(?:absente?s?|inexistante?s?|non\s+retrouvee?s?|"
    r"non\s+visualisee?s?|non\s+presente?s?|"
    r"n'est\s+pas\s+retrouvee?s?)\b"
)
# Une négation suivie d'un qualificatif ne nie qu'une sous-catégorie :
# « absence de masse suspecte » ne veut pas dire « pas de masse ».
_QUALIFIER = re.compile(
    r"\b(?:suspect(?:e|es)?|evident(?:e|es)?|vasculaires?|sequel+aires?|"
    r"benign?e?s?|benin(?:s)?|malign?e?s?|malin(?:s)?|kystiques?|palpables?)\b"
)
_QUALIFIER_STOP = re.compile(r"[,;:!?\n]|\b(?:et|ou|mais|avec|sans|ni)\b")
_LIST_CONTINUATION = re.compile(
    r"^(?:et|ou|ni|ainsi\s+que|de|d['’]|du|des|la|le|les|l['’])\b"
)
_ADENOPATHIE_ABSENCE = re.compile(
    r"\b(?:libres?|non\s+palpables?|normales?|normaux?)\b"
)


def _aliases_for(term: str) -> tuple[str, ...]:
    canonical = normalize(term).strip()
    return _ALIASES.get(canonical, (canonical,))


def _term_pattern(term: str) -> re.Pattern[str]:
    aliases = sorted(_aliases_for(term), key=len, reverse=True)
    return re.compile(r"\b(?:%s)\b" % "|".join(re.escape(alias) for alias in aliases))


def _is_adenopathie(term: str) -> bool:
    return normalize(term).strip() == "adenopathie"


def _last_reset_before(text: str, position: int) -> int:
    """Position après laquelle une négation antérieure ne porte plus sur `position`."""
    start = 0
    for pattern in (_REPORT_BOUNDARY, _CONTRAST, _POSITIVE_MARKER, _CLAUSE_CONJUNCTION):
        for match in pattern.finditer(text, 0, position):
            start = max(start, match.end())

    for comma in re.finditer(r",", text[:position]):
        after = comma.end()
        rest = text[after:].lstrip()
        if rest and not _LIST_CONTINUATION.match(rest):
            start = max(start, after)
    return start


def _is_qualified_negation(text: str, match: re.Match[str]) -> bool:
    tail = text[match.end() : min(len(text), match.end() + 60)]
    stop = _QUALIFIER_STOP.search(tail)
    if stop is not None:
        tail = tail[: stop.start()]
    return _QUALIFIER.search(tail) is not None


def _classify_occurrence(text: str, term: str, match: re.Match[str]) -> str:
    """Classe une occurrence : 'negative', 'qualified' ou 'positive'."""
    if _is_adenopathie(term):
        tail = text[match.start() : min(len(text), match.end() + 40)]
        boundary = re.search(r"[.;!?\n]", tail)
        if boundary is not None:
            tail = tail[: boundary.start()]
        if _ADENOPATHIE_ABSENCE.search(tail):
            return "negative"

    clause_start = _last_reset_before(text, match.start())
    if _NEGATION_CUE.search(text[clause_start : match.start()]):
        return "qualified" if _is_qualified_negation(text, match) else "negative"

    # Négation postposée : « masse absente », « masse non retrouvée ».
    tail = text[match.end() : min(len(text), match.end() + 40)]
    stop = _QUALIFIER_STOP.search(tail)
    if stop is not None:
        tail = tail[: stop.start()]
    if _POST_NEGATION.search(tail):
        return "negative"

    return "positive"


def _state_for_term(text: str, term: str) -> int | None:
    pattern = _term_pattern(term)
    matches = list(pattern.finditer(text))
    if not matches:
        return None

    classifications = {_classify_occurrence(text, term, match) for match in matches}
    if "positive" in classifications:
        return 1
    if "negative" in classifications:
        return 0
    # Seulement des négations qualifiées : signe non mentionné de façon exploitable.
    return None


def extract_sign_state(text_norm: str, terms: list[str]) -> int | None:
    """1 = signe présent ; 0 = absence explicitement écrite ; None = non mentionné. Gère les négations
    en liste ('pas de A, de B ou d'C') et les propositions ('présence de A, sans B').

    Ticket : S6-SA-1, S6-SA-2
    """
    text = normalize(text_norm)
    if not text or not terms:
        return None

    states = [_state_for_term(text, term) for term in terms]
    if 1 in states:
        return 1
    if 0 in states:
        return 0
    return None

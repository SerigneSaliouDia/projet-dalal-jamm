"""Extraction BI-RADS / ACR avec latéralité (Sprint 5).

Règles du projet :
- conserver droite / gauche quand le rapport les précise ;
- plusieurs valeurs différentes pour le MÊME côté = contradiction (jamais de valeur choisie en silence) ;
- ne jamais recopier une valeur sur l'autre côté sans que le rapport le dise (« bilatéral »).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from dalal_jamm.reports.normalize import normalize

_ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}
_ACR_KEYWORD = r"(?:acr|bi-?rads)"
_ACR_VALUE = r"(?:4[abc]?|[1-356]|vi|iv|v|i{1,3})"

# Séparateurs fréquents entre « ACR » et la valeur. On reste prudent : on ne saute
# jamais une lettre / un chiffre, qui pourrait contenir une vraie information.
_ACR = re.compile(
    rf"\b{_ACR_KEYWORD}(?![a-z])\s*[-:;.,°*_]?\s*(?P<value>{_ACR_VALUE})\b",
    re.IGNORECASE,
)

# Le côté le plus proche DANS LE MÊME segment gagne. Les formes longues sont
# placées en premier pour éviter une lecture partielle (ex. « sein droit » -> « droit »).
_SIDE = re.compile(
    r"\b(?P<side>"
    r"sein\s+droit|sein\s+gauche|"
    r"cote\s+droit|cote\s+gauche|"
    r"a\s+droite|a\s+droit|a\s+gauche|"
    r"droite|droit|gauche"
    r")\b",
    re.IGNORECASE,
)

# « bilatéral » ne compte que s'il s'applique à CET ACR, pas à « mammographie
# bilatérale », « examen bilatéral » ou un autre mot « bilatéral » du segment.
_BILATERAL_AFTER_ACR = re.compile(r"^\s*[-:;.,°*_]?\s*\bbilateral(?:e|aux)?\b", re.IGNORECASE)


def _normalize_value(raw: str) -> str:
    """Normalise ACR4A / ACR 4A / romains / 4A-4C individuels ; renvoie '' si invalide."""
    low = raw.lower()
    compact = re.sub(r"\s+", "", low)

    if compact in _ROMAN:
        return _ROMAN[compact]

    if compact == "4":
        return "4"
    if compact in {"4a", "4b", "4c"}:
        return compact[:1] + compact[1:].upper()
    if compact in {"1", "2", "3", "5", "6"}:
        return compact

    return ""


def _side_name(match: re.Match[str]) -> str:
    raw = re.sub(r"\s+", " ", match.group("side").lower())
    return "left" if "gauche" in raw else "right"


def _side_options(
    segment: str, acr_start: int, acr_end: int, segment_offset: int = 0
) -> list[tuple[int, str, tuple[int, int]]]:
    """Options `(distance, côté, token_span_global)`, triées par proximité, sans lire hors segment."""
    options: list[tuple[int, str, tuple[int, int]]] = []

    for side_match in _SIDE.finditer(segment):
        start, end = side_match.span()
        if end <= acr_start:
            distance = acr_start - end
        elif start >= acr_end:
            distance = start - acr_end
        else:
            distance = 0
        token_span = (segment_offset + start, segment_offset + end)
        options.append((distance, _side_name(side_match), token_span))

    options.sort(key=lambda option: option[0])
    return options


def _pick_available(
    options: list[tuple[int, str, tuple[int, int]]], excluded_tokens: set[tuple[int, int]]
) -> tuple[int, str, tuple[int, int]] | None | str:
    """Meilleur candidat disponible, 'conflict' si deux côtés sont à égalité, None si absent."""
    available = [option for option in options if option[2] not in excluded_tokens]
    if not available:
        return None

    min_distance = min(option[0] for option in available)
    closest = [option for option in available if option[0] == min_distance]
    if len({option[1] for option in closest}) > 1:
        return "conflict"
    return closest[0]


def _has_conflict(values: list[str]) -> bool:
    return len(set(values)) > 1


@dataclass
class BiradsResult:
    global_: str | None = None  # valeur unique valable pour les deux seins
    right: str | None = None  # '1'..'6', '4A', '4B', '4C'
    left: str | None = None
    laterality: str | None = None  # 'bilateral', 'asymetrique', 'droite', 'gauche', None
    contradiction: bool = False
    note: str | None = None


def extract_birads(conclusion_norm: str) -> BiradsResult:
    """Extrait BI-RADS / ACR par segmentation autour de chaque valeur trouvée.

    Entrée : conclusion normalisée ou originale (minuscules / accents non indispensables ;
    on applique `normalize`, sans jamais renvoyer le texte normalisé à la place de l'original).

    Tickets : S5-SA-1, S5-SA-2 ; contradictions exposées pour S5-MA-1 sans choix silencieux.
    """
    if not conclusion_norm:
        return BiradsResult()

    conclusion = normalize(conclusion_norm)
    matches = []
    for m in _ACR.finditer(conclusion):
        value = _normalize_value(m.group("value"))
        if value:
            matches.append((m, value))

    if not matches:
        return BiradsResult()

    findings: list[tuple[str, str | None]] = []
    notes: list[str] = []
    contradiction = False

    options_by_acr: list[list[tuple[int, str, tuple[int, int]]]] = []
    scan_side: list[bool] = []

    for i, (m, value) in enumerate(matches):
        acr_start = m.start()
        acr_end = m.end()
        segment_start = matches[i - 1][0].end() if i > 0 else 0
        segment_end = matches[i + 1][0].start() if i + 1 < len(matches) else len(conclusion)
        segment = conclusion[segment_start:segment_end]

        local_acr_start = acr_start - segment_start
        local_acr_end = acr_end - segment_start

        if _BILATERAL_AFTER_ACR.search(segment[local_acr_end:]):
            findings.append((value, "bilateral"))
            options_by_acr.append([])
            scan_side.append(False)
            continue

        options_by_acr.append(_side_options(segment, local_acr_start, local_acr_end, segment_start))
        scan_side.append(True)
        findings.append((value, None))

    # Un même mot « droit / droite / gauche / sein droit ... » entre deux ACR
    # ne peut pas être compté pour les deux. Le plus proche gagne ; le perdant
    # prend son meilleur autre candidat, sinon il reste sans côté.
    choices: dict[int, tuple[int, str, tuple[int, int]] | None | str] = {}
    for i, scan in enumerate(scan_side):
        if scan:
            choices[i] = _pick_available(options_by_acr[i], set())

    shared_tokens: dict[tuple[int, int], list[int]] = {}
    for i, choice in choices.items():
        if isinstance(choice, tuple):
            shared_tokens.setdefault(choice[2], []).append(i)

    for token, claimants in shared_tokens.items():
        if len(claimants) == 1:
            continue

        claimants.sort(key=lambda i: (choices[i][0] if isinstance(choices[i], tuple) else 0, i))  # type: ignore[index]
        losers = claimants[1:]
        for loser in losers:
            excluded = {token}
            excluded.update(
                choice[2] for j, choice in choices.items() if j != loser and isinstance(choice, tuple)
            )
            choices[loser] = _pick_available(options_by_acr[loser], excluded)

    for i, choice in choices.items():
        value = findings[i][0]
        if isinstance(choice, tuple):
            findings[i] = (value, choice[1])
        elif choice == "conflict":
            findings[i] = (value, "conflict")
            contradiction = True
            notes.append("plusieurs cotes a egale distance dans le meme segment")
        else:
            findings[i] = (value, None)

    right_vals = [v for v, side in findings if side == "right"]
    left_vals = [v for v, side in findings if side == "left"]
    global_vals = [v for v, side in findings if side is None]
    bilateral_vals = [v for v, side in findings if side == "bilateral"]

    right_conflict = _has_conflict(right_vals)
    left_conflict = _has_conflict(left_vals)
    bilateral_conflict = _has_conflict(bilateral_vals)
    conflicted_sides: list[str] = []
    if right_conflict:
        conflicted_sides.append("droite")
    if left_conflict:
        conflicted_sides.append("gauche")

    if bilateral_vals:
        if len(bilateral_vals) == 1 and not (right_vals or left_vals or global_vals or contradiction):
            value = bilateral_vals[0]
            return BiradsResult(
                global_=value,
                right=value,
                left=value,
                laterality="bilateral",
            )

        contradiction = True
        if bilateral_conflict:
            notes.append("valeurs divergentes pour un cote bilateral")
        if right_vals or left_vals or global_vals or bilateral_conflict:
            notes.append("valeurs divergentes avec un autre cote ou une valeur globale")

    contradiction = contradiction or right_conflict or left_conflict or bilateral_conflict

    if conflicted_sides:
        notes.append("valeurs divergentes pour le cote " + " et ".join(conflicted_sides))

    result = BiradsResult(contradiction=contradiction)

    if bilateral_vals and not contradiction:
        # Ce chemin n'est atteint qu'avec d'autres informations à preserver ;
        # le cas bilatéral simple a déjà été renvoyé ci-dessus.
        value = bilateral_vals[0]
        result.global_ = value
        result.right = value
        result.left = value
        result.laterality = "bilateral"

    result.right = None if right_conflict else (result.right or (right_vals[0] if right_vals else None))
    result.left = None if left_conflict else (result.left or (left_vals[0] if left_vals else None))
    result.global_ = result.global_ or (global_vals[0] if global_vals else None)

    if result.right and result.left and not result.laterality:
        result.laterality = "asymetrique" if result.right != result.left else "bilateral"
    elif result.right and not result.left and not result.laterality:
        result.laterality = "droite"
    elif result.left and not result.right and not result.laterality:
        result.laterality = "gauche"

    if contradiction:
        result.note = "; ".join(dict.fromkeys(notes)) or "valeurs divergentes pour le meme cote"

    return result

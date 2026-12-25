"""Extraction BI-RADS / ACR avec latéralité (Sprint 5).

Règles du projet :
- conserver droite / gauche quand le rapport les précise ;
- plusieurs valeurs différentes pour le MÊME côté = contradiction (jamais de valeur choisie en silence) ;
- ne jamais recopier une valeur sur l'autre côté sans que le rapport le dise (« bilatéral »).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}

_ACR = re.compile(r"\b(?:acr|bi-?rads)\s*(\d[abc]?|vi|iv|v|i{1,3})\b")
_RIGHT = re.compile(r"\b(?:a\s+)?droite?\b")
_LEFT = re.compile(r"\b(?:a\s+)?gauche\b")
_BILATERAL = re.compile(r"\bbilateral\b")
_SEIN_RIGHT = re.compile(r"\bsein\s+droit\b")
_SEIN_LEFT = re.compile(r"\bsein\s+gauche\b")


def _normalize_value(raw: str) -> str:
    low = raw.lower()
    if low in _ROMAN:
        return _ROMAN[low]
    if len(low) > 1 and low[-1].isalpha() and low[0].isdigit():
        return low[:-1] + low[-1].upper()
    return low


def _value_rank(value: str) -> tuple[int, int]:
    suffix_rank = {"": 0, "A": 1, "B": 2, "C": 3}
    suffix = value[1:] if len(value) > 1 else ""
    return int(value[0]), suffix_rank[suffix]


@dataclass
class BiradsResult:
    global_: str | None = None   # valeur unique valable pour les deux seins
    right: str | None = None     # '1'..'6', '4A', '4B', '4C'
    left: str | None = None
    laterality: str | None = None  # 'bilateral', 'asymetrique', 'droite', 'gauche', None
    contradiction: bool = False
    note: str | None = None


def extract_birads(conclusion_norm: str) -> BiradsResult:
    """Entrée : conclusion normalisée (minuscules, sans accents).

    Ticket : S5-SA-1, S5-MA-1
    """
    if not conclusion_norm:
        return BiradsResult()

    matches = list(_ACR.finditer(conclusion_norm))
    if not matches:
        return BiradsResult()

    findings: list[tuple[str, str | None]] = []

    for i, m in enumerate(matches):
        value = _normalize_value(m.group(1))

        after_start = m.end()
        after_end = matches[i + 1].start() if i + 1 < len(matches) else len(conclusion_norm)
        before_start = matches[i - 1].end() if i > 0 else 0
        after_text = conclusion_norm[after_start:after_end]
        before_text = conclusion_norm[before_start:m.start()]

        if _BILATERAL.search(after_text):
            findings.append((value, "bilateral"))
            continue

        side = None
        r_after = _RIGHT.search(after_text)
        l_after = _LEFT.search(after_text)
        if r_after and (not l_after or r_after.start() < l_after.start()):
            side = "right"
        elif l_after and (not r_after or l_after.start() < r_after.start()):
            side = "left"

        if side is None:
            if _SEIN_RIGHT.search(before_text):
                side = "right"
            elif _SEIN_LEFT.search(before_text):
                side = "left"

        findings.append((value, side))

    right_vals = [v for v, s in findings if s == "right"]
    left_vals = [v for v, s in findings if s == "left"]
    global_vals = [v for v, s in findings if s is None]
    bilateral_vals = [v for v, s in findings if s == "bilateral"]

    if bilateral_vals:
        return BiradsResult(
            global_=bilateral_vals[0], right=bilateral_vals[0], left=bilateral_vals[0],
            laterality="bilateral",
        )

    contradiction = len(set(right_vals)) > 1 or len(set(left_vals)) > 1
    result = BiradsResult(contradiction=contradiction)

    if contradiction:
        result.note = "valeurs divergentes pour le meme cote"
        result.right = None if len(set(right_vals)) > 1 else (right_vals[0] if right_vals else None)
        result.left = None if len(set(left_vals)) > 1 else (left_vals[0] if left_vals else None)
        return result

    result.right = right_vals[0] if right_vals else None
    result.left = left_vals[0] if left_vals else None
    all_values = global_vals + right_vals + left_vals
    result.global_ = max(all_values, key=_value_rank) if all_values else None

    if result.right and result.left:
        result.laterality = "asymetrique" if result.right != result.left else "bilateral"
    elif result.right:
        result.laterality = "droite"
    elif result.left:
        result.laterality = "gauche"

    return result

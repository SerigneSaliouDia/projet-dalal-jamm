"""Densité mammaire par sein (Sprint 5)."""

from __future__ import annotations

import re

_DENSITY_PATTERN = re.compile(r"\btype\s+([abcd])\b", re.IGNORECASE)


def extract_density(section_norm: str) -> str | None:
    """Retourne A, B, C ou D pour UNE section de sein. Jamais de valeur recopiée de l'autre sein.

    Ticket : S5-MA-2
    """
    if not section_norm:
        return None
    m = _DENSITY_PATTERN.search(section_norm)
    if m:
        return m.group(1).upper()
    return None

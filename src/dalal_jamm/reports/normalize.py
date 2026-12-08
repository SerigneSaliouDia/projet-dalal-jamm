"""Normalisation du texte : recherche sur le normalisé, stockage sur l'original (Sprint 4)."""

from __future__ import annotations

import re
import unicodedata

_APOSTROPHES = str.maketrans(
    {
        "\u2018": "'",  # ‘
        "\u2019": "'",  # ’
        "\u02bc": "'",  # ʼ
        "\u02b9": "'",  # ʹ
        "\u2032": "'",  # ′
        "\u00b4": "'",  # ´
        "\u0060": "'",  # `
    }
)

# Ligatures qui ne se décomposent pas en NFD mais ne doivent pas dépendre de leur forme accentuée.
_LIGATURES = str.maketrans({"œ": "oe", "æ": "ae"})

_SPACES_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Retourne une clé de recherche normalisée ; ne modifie ni n'écrase jamais le texte original.

    - minuscules ;
    - accents retirés ;
    - apostrophes `'`, `‘`, `’`, `ʼ`, `ʹ`, `′`, `´`, backtick unifiées en `'` ;
    - espaces ordinaires, insécables, fines, tabulations et retours ligne unifiés en un espace ;
    - `œ` / `æ` translittérés en `oe` / `ae`.

    Usage : tester `normalize(terme) in normalize(original)` ou comparer des clés normalisées,
    puis renvoyer/garder `original`, pas la version normalisée. Sert à CHERCHER, jamais à stocker.

    Ticket : S4-SA-2
    """
    # NFD + suppression des marques combinantes retire les accents sans exiger une liste
    # lettre par lettre. Les originaux restent intacts : `normalize` renvoie une nouvelle chaîne.
    folded = unicodedata.normalize("NFD", text.lower().translate(_APOSTROPHES))
    without_accents = "".join(c for c in folded if unicodedata.category(c) != "Mn")
    without_accents = without_accents.translate(_LIGATURES)
    return _SPACES_RE.sub(" ", without_accents).strip()

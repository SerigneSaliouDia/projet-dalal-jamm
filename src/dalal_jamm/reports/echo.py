"""Complément échographique (Sprint 7).

Le texte original est conservé dans `description` ; seules les clés servant à chercher ou classer
sont normalisées. Une anomalie n'est jamais transformée en kyste par défaut : le type `kyste`
n'est retenu que si le mot « kyste » est écrit. Une « formation kystique » reste donc une
`formation` avec le caractéristique `aspect_kystique=True`.
"""

from __future__ import annotations

import re

from dalal_jamm.reports.negation import extract_sign_state
from dalal_jamm.reports.normalize import normalize

_SIDE_HEADER = re.compile(r"^\s*(?:[-–•]\s*)?sein\s+(droit|gauche)\s*:")
_BILATERAL = re.compile(
    r"\b(?:bilater(?:al(?:e|es)?|aux)|des\s+deux\s+seins|les\s+deux\s+seins)\b"
)
_RIGHT = re.compile(r"\b(?:sein\s+droit|cote\s+droit|a\s+droite?|droit(?:e)?)\b")
_LEFT = re.compile(r"\b(?:sein\s+gauche|cote\s+gauche|a\s+gauche|gauche)\b")
_SECTION_RESET = re.compile(r"^\s*(?:aires?|creux)\b[^:]{0,30}:")

_SEGMENT_SEP = re.compile(
    r"\n+"
    r"|;\s*"
    r"|(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Ý])"
    r"|\s+[-–•]\s+"
    r"|(?=\bsein\s+(?:droit|gauche)\s*:)"
    r"|(?=\b[KN]\d+\s*:)"
    r"|\s+(?=\bil\s+s['’]y\s+associe\b|\bil\s+s['’]associe\b|\bune\s+autre\s+formation\b)",
    re.IGNORECASE,
)

# Ordre de priorité : un terme plus spécifique (galactocèle, ectasie, adénopathie) prime sur un
# terme générique présent dans la même description.
_TYPE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("galactocele", re.compile(r"\bgalactoceles?\b")),
    (
        "ectasie_canalaire",
        re.compile(r"\bectasies?\s+canalaires?\b|\bdilatations?\s+(?:canalaires?|des\s+canaux)\b"),
    ),
    ("adenopathie", re.compile(r"\badenopathies?\b")),
    ("ganglion", re.compile(r"\bganglion(?:s|naires?)?\b")),
    ("kyste", re.compile(r"\bkystes?\b")),
    ("abces", re.compile(r"\babces\b")),
    ("masse", re.compile(r"\bmasses?\b")),
    ("nodule", re.compile(r"\bnodules?\b")),
    ("formation", re.compile(r"\bformations?\b")),
    ("lesion", re.compile(r"\blesions?\b")),
    ("anomalie", re.compile(r"\banomalies?\b")),
)

_POST_NEGATED = re.compile(
    r"\b(?:n'est|n'ont|n'a)\s+pas\s+(?:ete\s+)?"
    r"(?:objectivee?s?|retrouvee?s?|visualisee?s?|mise?s?\s+en\s+evidence)\b"
    r"|\bnon\s+(?:objectivee?s?|retrouvee?s?|visualisee?s?|presente?s?)\b"
)

_TRIPLE_SIZE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(?:x|×|\*)\s*(\d+(?:[.,]\d+)?)"
    r"(?:\s*(?:x|×|\*)\s*(\d+(?:[.,]\d+)?))?\s*(mm|cm)?",
    re.IGNORECASE,
)
_SINGLE_SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(mm|cm)\b", re.IGNORECASE)
_HOUR = re.compile(r"\b(\d{1,2})\s*h(?:eures?)?\b")
_DISTANCE_MAMELON = re.compile(
    r"\b(\d+(?:[.,]\d+)?)\s*(cm|mm)\s+(?:du|au)\s+mamelon\b"
)


def _float(value: str) -> float:
    return float(value.replace(",", "."))


def _extract_dimensions(segment: str) -> list[dict]:
    """Dimensions explicites (mm), sans confondre un nombre isolé avec une mesure."""
    dimensions: list[dict] = []
    covered: list[tuple[int, int]] = []

    for match in _TRIPLE_SIZE.finditer(segment):
        unit = (match.group(4) or "mm").lower()
        factor = 10.0 if unit == "cm" else 1.0
        values = [
            _float(match.group(index)) * factor
            for index in (1, 2, 3)
            if match.group(index) is not None
        ]
        dimensions.append(
            {
                "brut": match.group(0).strip(),
                "longueur_mm": values[0],
                "largeur_mm": values[1],
                "profondeur_mm": values[2] if len(values) > 2 else None,
                "unite_source": unit,
            }
        )
        covered.append(match.span())

    for match in _SINGLE_SIZE.finditer(segment):
        if any(start <= match.start() < end for start, end in covered):
            continue
        unit = match.group(2).lower()
        factor = 10.0 if unit == "cm" else 1.0
        dimensions.append(
            {
                "brut": match.group(0).strip(),
                "longueur_mm": _float(match.group(1)) * factor,
                "largeur_mm": None,
                "profondeur_mm": None,
                "unite_source": unit,
            }
        )

    return dimensions


def _matches(text: str, patterns: list[tuple[str, str]]) -> list[str]:
    found: list[str] = []
    for label, pattern in patterns:
        if re.search(pattern, text):
            found.append(label)
    return found


def _extract_characteristics(segment: str) -> dict:
    text = normalize(segment)

    echogenicite = None
    for label, pattern in (
        ("anechogene", r"\banechogenes?\b"),
        ("hypoechogene", r"\bhypo[\s-]?echogenes?\b"),
        ("isoechogene", r"\biso[\s-]?echogenes?\b"),
        ("hyperechogene", r"\bhyper[\s-]?echogenes?\b"),
        ("echogene", r"\bechogenes?\b"),
    ):
        if re.search(pattern, text):
            echogenicite = label
            break

    homogeneite = None
    if re.search(r"\bheterogenes?\b", text):
        homogeneite = "heterogene"
    elif re.search(r"\bhomogenes?\b", text):
        homogeneite = "homogene"

    contours = _matches(
        text,
        [
            ("bien_limite", r"\bbien\s+limite(?:e|es|s)?\b|\bcirconscrit(?:e|es|s)?\b"),
            ("mal_limite", r"\bmal\s+limite(?:e|es|s)?\b"),
            ("reguliers", r"\bregulier(?:e|es|s)?\b"),
            ("irreguliers", r"\birregulier(?:e|es|s)?\b"),
            ("spicules", r"\bspicul(?:e|es|s|ee|ees)\b"),
            ("microlobules", r"\bmicro-?lobul(?:e|es|s|ee|ees)\b"),
            ("lobules", r"\blobul(?:e|es|s|ee|ees)\b"),
        ],
    )

    forme = _matches(
        text,
        [
            ("arrondie", r"\barrondi(?:e|es|s)\b"),
            ("ovalaire", r"\bovalaires?\b|\bovale(?:s)?\b"),
            ("lobulee", r"\blobulee?s?\b"),
            ("irreguliere", r"\birreguliere?s?\b"),
        ],
    )

    if re.search(r"\b(?:non\s+parallele|perpendiculaire)\b", text):
        grand_axe = "perpendiculaire"
    elif re.search(r"\bparalleles?\b", text):
        grand_axe = "parallele"
    else:
        grand_axe = None

    if re.search(r"\b(?:sans|absence\s+de)\s+renforcement\b", text):
        renforcement_posterieur: bool | None = False
    elif re.search(r"\brenforcement\b", text):
        renforcement_posterieur = True
    else:
        renforcement_posterieur = None

    if re.search(r"\b(?:avasculaire|non\s+vascularisee?s?|sans\s+caractere\s+vasculaire)\b", text):
        vascularisation: str | None = "avasculaire"
    elif re.search(
        r"\b(?:hypervasculaire|vascularisee?s?|prenant\s+le\s+doppler|spots?\s+vasculaires?)\b",
        text,
    ):
        vascularisation = "vascularisee"
    else:
        vascularisation = None

    if re.search(r"\b(?:sans\s+materiel\s+endoluminal|sans\s+lesion\s+endoluminale)\b", text):
        materiel_endoluminal: bool | None = False
    elif re.search(r"\b(?:materiel\s+endoluminal|lesion\s+endoluminale)\b", text):
        materiel_endoluminal = True
    else:
        materiel_endoluminal = None

    return {
        "echogenicite": echogenicite,
        "homogeneite": homogeneite,
        "contours": contours,
        "forme": forme,
        "grand_axe": grand_axe,
        "renforcement_posterieur": renforcement_posterieur,
        "vascularisation": vascularisation,
        "materiel_endoluminal": materiel_endoluminal,
        "aspect_kystique": True if re.search(r"\bkystiques?\b", text) else None,
    }


def _extract_location(segment: str) -> dict:
    text = normalize(segment)

    quadrant = None
    if re.search(r"\bqse\b|\bquadrant\s+supero[\s-]?externe\b|\bsupero[\s-]?externe\b", text):
        quadrant = "QSE"
    elif re.search(r"\bqie\b|\bquadrant\s+infero[\s-]?externe\b|\binfero[\s-]?externe\b", text):
        quadrant = "QIE"
    elif re.search(r"\bqsi\b|\bquadrant\s+supero[\s-]?interne\b|\bsupero[\s-]?interne\b", text):
        quadrant = "QSI"
    elif re.search(r"\bqii\b|\bquadrant\s+infero[\s-]?interne\b|\binfero[\s-]?interne\b", text):
        quadrant = "QII"
    elif re.search(r"\bunion\s+des\s+quadrants\s+superieurs?\b", text):
        quadrant = "union_quadrants_superieurs"
    elif re.search(r"\bunion\s+des\s+quadrants\s+inferieurs?\b", text):
        quadrant = "union_quadrants_inferieurs"
    elif re.search(r"\bunion\s+des\s+quadrants\s+externes?\b", text):
        quadrant = "union_quadrants_externes"
    elif re.search(r"\bunion\s+des\s+quadrants\s+internes?\b", text):
        quadrant = "union_quadrants_internes"

    hour_match = _HOUR.search(text)
    heure = f"{int(hour_match.group(1))}h" if hour_match is not None else None

    distance_match = _DISTANCE_MAMELON.search(text)
    distance_cm = None
    if distance_match is not None:
        distance_cm = _float(distance_match.group(1))
        if distance_match.group(2).lower() == "mm":
            distance_cm /= 10.0

    region = None
    if re.search(r"\b(?:creux\s+)?axillaire\b", text):
        region = "axillaire"
    elif re.search(r"\bretro[\s-]?(?:areolaire|mamelonnaire)\b", text):
        region = "retro_areolaire"
    elif re.search(r"\bintra[\s-]?mammaire\b", text):
        region = "intra_mammaire"
    elif re.search(r"\bsous[\s-]?cutane(?:e|s)?\b", text):
        region = "sous_cutane"

    return {
        "quadrant": quadrant,
        "heure": heure,
        "distance_mamelon_cm": distance_cm,
        "region": region,
    }


def _detect_type(text: str) -> tuple[str, str] | None:
    for lesion_type, pattern in _TYPE_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            return lesion_type, match.group(0)
    return None


def _is_negated(segment: str, negation_term: str) -> bool:
    if _POST_NEGATED.search(normalize(segment)):
        return True
    if extract_sign_state(segment, [negation_term]) == 0:
        return True
    return False


def _side_of_segment(segment_norm: str) -> str | None:
    header = _SIDE_HEADER.match(segment_norm)
    if header is not None:
        return header.group(1)

    bilateral = _BILATERAL.search(segment_norm) is not None
    right = _RIGHT.search(segment_norm) is not None
    left = _LEFT.search(segment_norm) is not None
    if bilateral or (right and left):
        return "bilateral"
    if right:
        return "droit"
    if left:
        return "gauche"
    return None


def _segments_with_side(echo_text: str) -> list[tuple[str, str]]:
    current_side: str | None = None
    result: list[tuple[str, str]] = []

    for raw_segment in _SEGMENT_SEP.split(echo_text):
        segment = raw_segment.strip(" \t\r\n-–•")
        if not segment:
            continue
        segment_norm = normalize(segment)
        if _SECTION_RESET.match(segment_norm):
            current_side = None
        explicit_side = _side_of_segment(segment_norm)
        if explicit_side is not None:
            current_side = explicit_side
        side = explicit_side or current_side or "non_lateralise"
        result.append((segment, side))

    return result


def _build_lesion(segment: str, side: str, lesion_type: str) -> dict:
    return {
        "type": lesion_type,
        "cote": side,
        "description": segment,
        "caracteristiques": _extract_characteristics(segment),
        "dimensions": _extract_dimensions(segment),
        "localisation": _extract_location(segment),
    }


def extract_echo(echo_text: str) -> dict:
    """Lésions par côté, descriptions, dimensions, caractéristiques. Ne transforme pas toute anomalie
    en kyste.

    Retourne un dictionnaire avec les clés `droit`, `gauche`, `bilateral` et `non_lateralise`.
    Chaque entrée est une liste de lésions ; une lésion non latéralisée dans le texte n'est
    jamais attribuée arbitrairement à un côté.

    Ticket : S7-SA-1
    """
    result: dict[str, list[dict]] = {
        "droit": [],
        "gauche": [],
        "bilateral": [],
        "non_lateralise": [],
    }
    if not echo_text or not echo_text.strip():
        return result

    for segment, side in _segments_with_side(echo_text):
        detected = _detect_type(normalize(segment))
        if detected is None:
            continue
        lesion_type, negation_term = detected
        if lesion_type == "adenopathie":
            # Le terme canonique active aussi la règle « aires libres » de la négation.
            negation_term = "adenopathie"
        if _is_negated(segment, negation_term):
            continue
        result[side].append(_build_lesion(segment, side, lesion_type))

    return result

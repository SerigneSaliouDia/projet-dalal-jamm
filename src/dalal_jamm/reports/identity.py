"""Extraction du nom et de la date depuis le texte d'un rapport (Sprint 3).

Le nom du fichier et le nom dans le document ne sont pas toujours identiques
(ex : fichier « aby seck » mais document « Aby GUEYE »).
Ce module extrait les informations DEPUIS LE TEXTE, puis compare avec le fichier.

Ticket : S3-SA-1
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from dalal_jamm.reports.reader import read_docx_ordered

_NAME_PATTERN = re.compile(
    r"Pr[ée]nom\s*&?\s*Nom\s*[:：]\s*(.+?)\s*DATE",
    re.IGNORECASE,
)

_DATE_PATTERN = re.compile(
    r"DATE\s*[:：]\s*([\d]{2}[./][\d]{2}[./][\d]{2,4}|[\d]{8})",
    re.IGNORECASE,
)

_AGE_PATTERN = re.compile(
    r"Age\s*[:：]\s*(\d+)\s*ans",
    re.IGNORECASE,
)


def _clean(text: str) -> str:
    """Retire les tabulations, espaces insécables et espaces multiples."""
    text = text.replace("\xa0", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", text).strip()


def extract_identity(text: str) -> dict:
    """Extrait le nom, la date et l'âge depuis le texte d'un rapport.

    Retourne un dict avec les clés :
    - patient_name : nom tel qu'écrit dans le document, ou None
    - study_date : date au format JJ.MM.AA ou JJ/MM/AA, ou None
    - age : âge en entier, ou None

    Si le document contient plusieurs rapports, retourne les infos du PREMIER.
    """
    cleaned = _clean(text)

    name_match = _NAME_PATTERN.search(cleaned)
    patient_name = _clean(name_match.group(1)) if name_match else None

    date_match = _DATE_PATTERN.search(cleaned)
    study_date = date_match.group(1).strip() if date_match else None

    age_match = _AGE_PATTERN.search(cleaned)
    age = int(age_match.group(1)) if age_match else None

    return {"patient_name": patient_name, "study_date": study_date, "age": age}


def extract_all_identities(text: str) -> list[dict]:
    """Extrait les identités de TOUS les rapports d'un document multi-rapport.

    Retourne une liste de dicts (un par rapport trouvé dans le texte).
    """
    cleaned = _clean(text)
    names = list(_NAME_PATTERN.finditer(cleaned))
    dates = list(_DATE_PATTERN.finditer(cleaned))
    ages = list(_AGE_PATTERN.finditer(cleaned))

    if not names:
        return []

    results = []
    for i, name_m in enumerate(names):
        name = _clean(name_m.group(1))
        date = dates[i].group(1).strip() if i < len(dates) else None
        age = int(ages[i].group(1)) if i < len(ages) else None
        results.append({"patient_name": name, "study_date": date, "age": age})
    return results


def name_from_filename(path: Path) -> str:
    """Extrait le nom depuis le nom du fichier (sans la date et l'extension).

    'aby seck 27.02.26.docx' → 'aby seck'
    'ADAMA CISSE 25.09.25.docx' → 'ADAMA CISSE'
    """
    stem = path.stem
    cleaned = re.sub(r"\s*\d{2}[./]\d{2}[./]\d{2,4}\s*$", "", stem)
    cleaned = re.sub(r"\s*-\s*$", "", cleaned)
    return cleaned.strip()


def _normalize_name(name: str) -> str:
    """Normalise un nom pour la comparaison (accents, casse, tri alphabétique)."""
    if not name:
        return ""
    text = unicodedata.normalize("NFD", name)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.lower().replace("-", " ").replace(".", " ")
    text = text.replace("'", "").replace("’", "")
    return " ".join(sorted(text.split()))


def compare_file_vs_document(path: Path) -> dict:
    """Compare le nom du fichier avec le nom extrait du document.

    Retourne un dict avec :
    - file_name : nom extrait du fichier
    - doc_name : nom extrait du document
    - doc_date : date extraite du document
    - doc_age : âge extrait du document
    - name_match : True si les noms normalisés sont identiques
    - n_reports : nombre de rapports dans le document
    """
    file_name = name_from_filename(path)
    text = read_docx_ordered(path)
    identities = extract_all_identities(text)

    doc_name = identities[0]["patient_name"] if identities else None
    doc_date = identities[0]["study_date"] if identities else None
    doc_age = identities[0]["age"] if identities else None

    if file_name and doc_name:
        name_match = _normalize_name(file_name) == _normalize_name(doc_name)
    else:
        name_match = False

    return {
        "file_name": file_name,
        "doc_name": doc_name,
        "doc_date": doc_date,
        "doc_age": doc_age,
        "name_match": name_match,
        "n_reports": len(identities),
    }

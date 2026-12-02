"""Association rapports <-> examens (Sprint 3).

Principe : on associe un rapport à un examen par une CLÉ = nom normalisé + date d'étude.
1. Correspondance exacte sur la clé.
2. Correspondance approchée (fuzzy) sur le nom quand la date correspond.
3. Sous le seuil de similarité = NON associé. On ne devine jamais.
"""

from __future__ import annotations

import difflib
import unicodedata

import pandas as pd

DEFAULT_THRESHOLD = 0.85


def normalize_name(name: str) -> str:
    """Normalise un nom pour la comparaison.

    Étapes :
    1. Retirer les accents : « Maïmouna » → « Maimouna »
    2. Tout en minuscules : « NDOUR » → « ndour »
    3. Retirer la ponctuation (tirets, apostrophes, points)
    4. Découper en mots, trier par ordre alphabétique : « Ndour Maimouna » = « Maimouna Ndour »
    5. Recoller avec un seul espace

    Le tri alphabétique résout le problème prénom/nom vs nom/prénom :
    « Maimouna Ndour » et « Ndour Maimouna » donnent tous les deux « maimouna ndour ».

    Ticket : S3-MA-1
    """
    if not name or not isinstance(name, str):
        return ""
    text = unicodedata.normalize("NFD", name)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.lower()
    text = text.replace("-", " ").replace(".", " ")
    text = text.replace("'", "").replace("’", "")
    words = sorted(text.split())
    return " ".join(words)


def normalize_date(date_str: str) -> str:
    """Normalise une date en format YYYYMMDD.

    Accepte : « 20260413 », « 13.04.26 », « 13/04/26 », « 13-04-26 ».
    Retourne une chaîne YYYYMMDD ou vide si non exploitable.
    """
    if not date_str or not isinstance(date_str, str):
        return ""
    text = date_str.strip()
    if len(text) == 8 and text.isdigit():
        return text
    for sep in (".", "/", "-"):
        if sep in text:
            parts = text.split(sep)
            if len(parts) == 3:
                d, m, y = parts
                if len(y) == 2:
                    y = "20" + y
                if len(d) <= 2 and len(m) <= 2 and len(y) == 4:
                    return f"{y}{m.zfill(2)}{d.zfill(2)}"
    return ""


def make_key(name: str, date: str) -> str:
    """Clé d'association : nom normalisé + date normalisée."""
    n = normalize_name(name)
    d = normalize_date(date)
    if not n or not d:
        return ""
    return f"{n}|{d}"


def fuzzy_score(name_a: str, name_b: str) -> float:
    """Score de similarité entre deux noms normalisés (0.0 à 1.0).

    Utilise SequenceMatcher de difflib (bibliothèque standard).
    """
    a = normalize_name(name_a)
    b = normalize_name(name_b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def match_reports_to_exams(
    reports: pd.DataFrame,
    exams: pd.DataFrame,
    report_name_col: str = "patient_name",
    report_date_col: str = "study_date",
    exam_name_col: str = "ident_patient_name",
    exam_date_col: str = "study_date",
    exam_id_col: str = "study_uid",
    threshold: float = DEFAULT_THRESHOLD,
) -> pd.DataFrame:
    """Associe chaque rapport à un examen. Trois résultats possibles :

    - match_type = 'exact'   : clé nom+date identique
    - match_type = 'fuzzy'   : même date, nom similaire au-dessus du seuil
    - match_type = 'none'    : pas d'association fiable (on ne devine jamais)

    Retourne le DataFrame reports avec les colonnes ajoutées :
    matched_exam_id, match_type, match_score.

    Ticket : S3-MA-1, S3-MA-3
    """
    reports = reports.copy()
    reports["_r_key"] = reports.apply(
        lambda r: make_key(str(r[report_name_col]), str(r[report_date_col])), axis=1
    )
    reports["_r_name_norm"] = reports[report_name_col].apply(lambda x: normalize_name(str(x)))
    reports["_r_date_norm"] = reports[report_date_col].apply(lambda x: normalize_date(str(x)))

    exam_keys = {}
    exam_by_date = {}
    for _, row in exams.iterrows():
        key = make_key(str(row[exam_name_col]), str(row[exam_date_col]))
        eid = row[exam_id_col]
        name_norm = normalize_name(str(row[exam_name_col]))
        date_norm = normalize_date(str(row[exam_date_col]))
        if key:
            exam_keys[key] = eid
        if date_norm:
            exam_by_date.setdefault(date_norm, []).append((name_norm, eid))

    matched_ids = []
    match_types = []
    match_scores = []

    for _, row in reports.iterrows():
        r_key = row["_r_key"]
        r_name = row["_r_name_norm"]
        r_date = row["_r_date_norm"]

        if r_key and r_key in exam_keys:
            matched_ids.append(exam_keys[r_key])
            match_types.append("exact")
            match_scores.append(1.0)
            continue

        if r_date and r_name and r_date in exam_by_date:
            best_score = 0.0
            best_id = None
            for e_name, e_id in exam_by_date[r_date]:
                score = difflib.SequenceMatcher(None, r_name, e_name).ratio()
                if score > best_score:
                    best_score = score
                    best_id = e_id
            if best_score >= threshold:
                matched_ids.append(best_id)
                match_types.append("fuzzy")
                match_scores.append(round(best_score, 3))
                continue

        matched_ids.append(None)
        match_types.append("none")
        match_scores.append(0.0)

    reports["matched_exam_id"] = matched_ids
    reports["match_type"] = match_types
    reports["match_score"] = match_scores
    reports = reports.drop(columns=["_r_key", "_r_name_norm", "_r_date_norm"])
    return reports

"""Rapport de couverture de l'association (Sprint 3)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

import pandas as pd


def _unique_ids(values: Iterable[object], label: str) -> set[str]:
    ids = pd.Series(list(values), dtype="string")
    if ids.isna().any() or ids.str.strip().eq("").any():
        raise ValueError(f"{label} contient un identifiant vide")
    normalized = ids.str.strip()
    if normalized.duplicated().any():
        raise ValueError(f"{label} contient des identifiants en double")
    return set(normalized.tolist())


def sample_matches_for_review(
    matches: pd.DataFrame,
    sample_size: int = 30,
    random_state: int = 42,
    report_column: str = "report_id",
    exam_column: str = "exam_id",
) -> pd.DataFrame:
    """Prépare un échantillon reproductible de liens pour une relecture humaine."""
    if not isinstance(sample_size, int) or isinstance(sample_size, bool) or sample_size < 1:
        raise ValueError("sample_size doit être un entier positif")
    if not isinstance(matches, pd.DataFrame):
        raise TypeError("matches doit être un DataFrame pandas")

    missing_columns = {report_column, exam_column} - set(matches.columns)
    if missing_columns:
        raise ValueError(f"Colonnes manquantes dans matches : {', '.join(sorted(missing_columns))}")

    pairs = matches[[report_column, exam_column]].copy()
    if pairs.isna().any().any():
        raise ValueError("matches contient un identifiant de rapport ou d'examen vide")
    pairs[report_column] = pairs[report_column].astype("string").str.strip()
    pairs[exam_column] = pairs[exam_column].astype("string").str.strip()
    if pairs[[report_column, exam_column]].eq("").any().any():
        raise ValueError("matches contient un identifiant de rapport ou d'examen vide")

    pairs = pairs.drop_duplicates().reset_index(drop=True)
    sample = pairs.sample(n=min(sample_size, len(pairs)), random_state=random_state).reset_index(drop=True)
    sample["review_verdict"] = ""
    sample["review_notes"] = ""
    return sample


def coverage_report(
    matches: pd.DataFrame,
    report_ids: Iterable[object],
    exam_ids: Iterable[object],
    report_column: str = "report_id",
    exam_column: str = "exam_id",
) -> dict:
    """Rapports sans examen, examens sans rapport, correspondances multiples ou ambiguës.

    `matches` contient une ligne par lien retenu, avec les colonnes d'identifiants.
    `report_ids` et `exam_ids` doivent contenir les inventaires COMPLETS : les liens seuls ne
    permettent pas de détecter les rapports ou examens absents de `matches`.

    Une correspondance est considérée multiple/ambiguë lorsqu'un rapport est lié à plusieurs
    examens ou qu'un examen est lié à plusieurs rapports.

    Ticket : S3-BA-1
    """
    if not isinstance(matches, pd.DataFrame):
        raise TypeError("matches doit être un DataFrame pandas")
    missing_columns = {report_column, exam_column} - set(matches.columns)
    if missing_columns:
        raise ValueError(f"Colonnes manquantes dans matches : {', '.join(sorted(missing_columns))}")

    all_reports = _unique_ids(report_ids, "report_ids")
    all_exams = _unique_ids(exam_ids, "exam_ids")

    links = matches[[report_column, exam_column]].copy()
    if links.isna().any().any():
        raise ValueError("matches contient un identifiant de rapport ou d'examen vide")
    links[report_column] = links[report_column].astype("string").str.strip()
    links[exam_column] = links[exam_column].astype("string").str.strip()
    if links[[report_column, exam_column]].eq("").any().any():
        raise ValueError("matches contient un identifiant de rapport ou d'examen vide")
    links = links.drop_duplicates()

    linked_reports = set(links[report_column].tolist())
    linked_exams = set(links[exam_column].tolist())
    unknown_reports = linked_reports - all_reports
    unknown_exams = linked_exams - all_exams
    if unknown_reports or unknown_exams:
        raise ValueError("matches contient des identifiants absents des inventaires complets")

    exams_by_report: dict[str, set[str]] = defaultdict(set)
    reports_by_exam: dict[str, set[str]] = defaultdict(set)
    for report_id, exam_id in links.itertuples(index=False, name=None):
        exams_by_report[report_id].add(exam_id)
        reports_by_exam[exam_id].add(report_id)

    multiple_exams = {
        report_id: sorted(exam_ids_for_report)
        for report_id, exam_ids_for_report in sorted(exams_by_report.items())
        if len(exam_ids_for_report) > 1
    }
    multiple_reports = {
        exam_id: sorted(report_ids_for_exam)
        for exam_id, report_ids_for_exam in sorted(reports_by_exam.items())
        if len(report_ids_for_exam) > 1
    }

    reports_without_exam = sorted(all_reports - linked_reports)
    exams_without_report = sorted(all_exams - linked_exams)
    return {
        "n_reports": len(all_reports),
        "n_exams": len(all_exams),
        "n_links": len(links),
        "reports_without_exam": reports_without_exam,
        "exams_without_report": exams_without_report,
        "multiple_exams_per_report": multiple_exams,
        "multiple_reports_per_exam": multiple_reports,
        "n_reports_without_exam": len(reports_without_exam),
        "n_exams_without_report": len(exams_without_report),
        "n_reports_with_multiple_exams": len(multiple_exams),
        "n_exams_with_multiple_reports": len(multiple_reports),
    }

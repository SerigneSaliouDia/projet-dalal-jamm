"""Tests du matching rapports <-> examens : accents, inversions, espaces, homonymes."""

import pandas as pd

from dalal_jamm.linking.matching import (
    fuzzy_score,
    make_key,
    match_reports_to_exams,
    normalize_date,
    normalize_name,
)

# --- normalize_name ---

def test_accents_are_removed():
    assert normalize_name("Maïmouna") == "maimouna"


def test_case_is_lowered():
    assert normalize_name("NDOUR") == "ndour"


def test_name_order_does_not_matter():
    """Prénom Nom et Nom Prénom donnent le même résultat."""
    assert normalize_name("Maimouna Ndour") == normalize_name("Ndour Maimouna")


def test_multiple_spaces_are_cleaned():
    assert normalize_name("  Maimouna   Ndour  ") == "maimouna ndour"


def test_hyphens_and_apostrophes_are_removed():
    assert normalize_name("N'Diaye") == normalize_name("Ndiaye")
    assert normalize_name("Mbacké-Gueye") == normalize_name("Mbacke Gueye")


def test_empty_or_none_gives_empty_string():
    assert normalize_name("") == ""
    assert normalize_name(None) == ""


# --- normalize_date ---

def test_dicom_date_format():
    assert normalize_date("20260413") == "20260413"


def test_dot_separated_date():
    assert normalize_date("13.04.26") == "20260413"


def test_slash_separated_date():
    assert normalize_date("13/04/26") == "20260413"


def test_dash_separated_date():
    assert normalize_date("13-04-26") == "20260413"


def test_empty_date():
    assert normalize_date("") == ""
    assert normalize_date(None) == ""


# --- make_key ---

def test_key_combines_name_and_date():
    key = make_key("Maimouna Ndour", "20260413")
    assert key == "maimouna ndour|20260413"


def test_key_is_empty_when_name_missing():
    assert make_key("", "20260413") == ""


def test_key_is_empty_when_date_missing():
    assert make_key("Maimouna Ndour", "") == ""


# --- fuzzy_score ---

def test_identical_names_score_one():
    assert fuzzy_score("Maimouna Ndour", "Maimouna Ndour") == 1.0


def test_similar_names_score_high():
    score = fuzzy_score("Maimouna Ndour", "Maimouna Ndor")
    assert score > 0.85


def test_different_names_score_low():
    score = fuzzy_score("Maimouna Ndour", "Awa Diallo")
    assert score < 0.5


# --- match_reports_to_exams ---

def make_reports(rows):
    return pd.DataFrame(rows, columns=["patient_name", "study_date"])


def make_exams(rows):
    return pd.DataFrame(rows, columns=["ident_patient_name", "study_date", "study_uid"])


def test_exact_match():
    reports = make_reports([("Maimouna Ndour", "20260413")])
    exams = make_exams([("Maimouna Ndour", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "exact"
    assert result.iloc[0]["matched_exam_id"] == "STUDY_1"


def test_exact_match_with_accent_and_order_difference():
    """Maïmouna Ndour dans le rapport, NDOUR MAIMOUNA dans l'examen → match exact."""
    reports = make_reports([("Maïmouna Ndour", "20260413")])
    exams = make_exams([("NDOUR MAIMOUNA", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "exact"


def test_fuzzy_match_above_threshold():
    """Nom légèrement différent (faute de frappe) → fuzzy match."""
    reports = make_reports([("Maimouna Ndor", "20260413")])
    exams = make_exams([("Maimouna Ndour", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "fuzzy"
    assert result.iloc[0]["match_score"] >= 0.85


def test_no_match_below_threshold():
    """Noms trop différents → pas d'association."""
    reports = make_reports([("Awa Diallo", "20260413")])
    exams = make_exams([("Maimouna Ndour", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "none"
    assert result.iloc[0]["matched_exam_id"] is None


def test_no_match_when_date_differs():
    """Même nom mais dates différentes → pas d'association."""
    reports = make_reports([("Maimouna Ndour", "20260413")])
    exams = make_exams([("Maimouna Ndour", "20260510", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "none"


def test_homonyms_same_date_exact():
    """Deux rapports homonymes le même jour, deux examens correspondants."""
    reports = make_reports([
        ("Fatou Diallo", "20260413"),
        ("Fatou Diallo", "20260413"),
    ])
    exams = make_exams([("Fatou Diallo", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert (result["match_type"] == "exact").all()
    assert (result["matched_exam_id"] == "STUDY_1").all()


def test_multiple_exams_multiple_reports():
    reports = make_reports([
        ("Maimouna Ndour", "20260413"),
        ("Awa Syll", "20260413"),
        ("Inconnu", "20260413"),
    ])
    exams = make_exams([
        ("Maimouna Ndour", "20260413", "S1"),
        ("Awa Syll", "20260413", "S2"),
    ])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["matched_exam_id"] == "S1"
    assert result.iloc[1]["matched_exam_id"] == "S2"
    assert result.iloc[2]["match_type"] == "none"


def test_dot_date_in_report_matches_dicom_date():
    """Date format rapport (13.04.26) matche avec format DICOM (20260413)."""
    reports = make_reports([("Ramata Kane", "13.04.26")])
    exams = make_exams([("Ramata Kane", "20260413", "STUDY_1")])
    result = match_reports_to_exams(reports, exams)
    assert result.iloc[0]["match_type"] == "exact"

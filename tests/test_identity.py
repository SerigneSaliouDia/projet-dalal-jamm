"""Tests d'extraction d'identité depuis les rapports DOCX (Sprint 3)."""

from pathlib import Path

from dalal_jamm.linking.matching import normalize_name
from dalal_jamm.reports.identity import (
    extract_all_identities,
    extract_identity,
    name_from_filename,
)


def test_extract_name_and_date():
    text = "MAMMOGRAPHIE\nPrénom\xa0& Nom\xa0\t: Maimouna Ndour\t\t DATE\xa0: 18.12.25\nAge\xa0: 45 ans"
    result = extract_identity(text)
    assert result["patient_name"] == "Maimouna Ndour"
    assert result["study_date"] == "18.12.25"
    assert result["age"] == 45


def test_extract_without_age():
    text = "Prénom & Nom : Awa Diallo  DATE : 13.04.26\nAge : ans"
    result = extract_identity(text)
    assert result["patient_name"] == "Awa Diallo"
    assert result["study_date"] == "13.04.26"
    assert result["age"] is None


def test_extract_empty_text():
    result = extract_identity("")
    assert result["patient_name"] is None
    assert result["study_date"] is None
    assert result["age"] is None


def test_extract_multiple_reports():
    text = (
        "Prénom & Nom : Alice DUPONT  DATE : 01.01.26\nAge : 50 ans\nCONCLUSION : ACR1\n"
        "Prénom & Nom : Bob MARTIN  DATE : 01.01.26\nAge : 60 ans\nCONCLUSION : ACR2\n"
    )
    results = extract_all_identities(text)
    assert len(results) == 2
    assert results[0]["patient_name"] == "Alice DUPONT"
    assert results[1]["patient_name"] == "Bob MARTIN"


def test_name_from_filename_strips_date():
    assert name_from_filename(Path("aby seck 27.02.26.docx")) == "aby seck"
    assert name_from_filename(Path("ADAMA CISSE 25.09.25.docx")) == "ADAMA CISSE"


def test_name_from_filename_strips_dash():
    assert name_from_filename(Path("DABO KONATE - 21.08.25.docx")) == "DABO KONATE"


def test_name_from_filename_no_date():
    assert name_from_filename(Path("SOPHIE ANNE BASSENE.docx")) == "SOPHIE ANNE BASSENE"


def test_normalize_name_accent_and_order():
    assert normalize_name("Maïmouna Ndour") == normalize_name("NDOUR MAIMOUNA")


def test_normalize_name_apostrophe():
    assert normalize_name("N'Diaye") == normalize_name("Ndiaye")

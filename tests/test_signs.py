"""Tests pour extract_signs (S6-MA-1) et colonnes evidence (S6-MA-2)."""

from dalal_jamm.reports.signs import extract_signs


def _empty_sections():
    return {
        "entete": "",
        "densite": "",
        "sein_droit": "",
        "sein_gauche": "",
        "echo": "",
        "conclusion": "",
    }


def test_signs_empty_sections():
    result = extract_signs(_empty_sections())
    for sign in ("masse", "calcification", "distorsion", "asymetrie", "adenopathie", "retraction"):
        for side in ("droit", "gauche"):
            assert result[f"{sign}_{side}"] is None
            assert result[f"evidence_{sign}_{side}"] is None


def test_sign_present():
    sections = _empty_sections()
    sections["sein_droit"] = "presence d'une masse spiculee"
    result = extract_signs(sections)
    assert result["masse_droit"] == 1
    assert result["evidence_masse_droit"] is not None
    assert result["masse_gauche"] is None


def test_sign_absent():
    sections = _empty_sections()
    sections["sein_gauche"] = "pas de masse, pas de calcification"
    result = extract_signs(sections)
    assert result["masse_gauche"] == 0
    assert result["calcification_gauche"] == 0
    assert result["evidence_masse_gauche"] is not None


def test_sign_qualified_negation():
    sections = _empty_sections()
    sections["sein_droit"] = "absence de masse suspecte"
    result = extract_signs(sections)
    assert result["masse_droit"] is None


def test_adenopathie_ganglionnaire_libre():
    sections = _empty_sections()
    sections["sein_gauche"] = "aires ganglionnaires : libres"
    result = extract_signs(sections)
    assert result["adenopathie_gauche"] == 0
    assert result["evidence_adenopathie_gauche"] is not None


def test_mixed_signs():
    sections = _empty_sections()
    sections["sein_droit"] = (
        "presence d'une masse spiculee associee a des microcalcifications, "
        "sans distorsion architecturale"
    )
    result = extract_signs(sections)
    assert result["masse_droit"] == 1
    assert result["calcification_droit"] == 1
    assert result["distorsion_droit"] == 0
    assert result["asymetrie_droit"] is None


def test_all_columns_present():
    """Vérifie que toutes les 24 colonnes sont retournées (6 signes x 2 côtés x 2)."""
    result = extract_signs(_empty_sections())
    assert len(result) == 24


def test_extract_signs_lateral_and_evidence():
    sections = {
        "entete": "",
        "densite": "",
        "sein_droit": "Présence d'une masse spiculée.",
        "sein_gauche": "Absence de masse.",
        "echo": "",
        "conclusion": "",
    }

    result = extract_signs(sections)

    assert result["masse_droit"] == 1
    assert result["masse_gauche"] == 0
    assert result["evidence_masse_droit"] == "Présence d'une masse spiculée."
    assert result["evidence_masse_gauche"] == "Absence de masse."


def test_explicit_bilateral_finding_applies_to_both_sides():
    result = extract_signs(
        {
            "entete": "",
            "densite": "",
            "sein_droit": "",
            "sein_gauche": "",
            "echo": "",
            "conclusion": "Présence d'une masse bilatérale.",
        }
    )

    assert result["masse_droit"] == 1
    assert result["masse_gauche"] == 1

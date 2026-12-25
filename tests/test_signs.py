from dalal_jamm.reports.signs import extract_signs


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

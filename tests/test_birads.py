"""Cas BI-RADS issus de l'audit (latéralité, inversions, contradictions)."""

import pytest

from dalal_jamm.reports.birads import extract_birads

# (conclusion normalisée, droite, gauche)
LATERALISED = [
    ("examen mammographique classe acr 4 a droite et acr 2 a gauche.", "4", "2"),
    ("examen mammographique classe acr 5 gauche et acr 2 a droite.", "2", "5"),
    ("examen mammographique classe acr 3 droit ; acr1 gauche.", "3", "1"),
    ("examen classe acr 4a a gauche et acr 1 a droite.", "1", "4A"),
    ("masse du sein droit classee acr 4. examen classe acr 2 a gauche.", "4", "2"),
    # formulations rencontrées dans les vrais rapports : fautes de frappe, côté sans « à », ordre inversé
    ("examen mammographique class acr 1 gauche et acr 3 droit (probable adeno fibrome).", "3", "1"),
    ("examen mammographique classe acr 2 a droit et acr 1 a gauche.", "2", "1"),
]



@pytest.mark.parametrize("text,right,left", LATERALISED)
def test_lateralised(text, right, left):
    r = extract_birads(text)
    assert (r.right, r.left) == (right, left)
    assert r.contradiction is False



def test_bilateral():
    r = extract_birads("examen mammographique classe acr 2 bilateral.")
    assert (r.global_, r.right, r.left, r.laterality) == ("2", "2", "2", "bilateral")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("acr 4a a droite et acr 2 a gauche", "4A"),
        ("acr 4c a droite", "4C"),
        ("bi-rads ii", "2"),
    ],
)
def test_global_is_highest_available_value(text, expected):
    assert extract_birads(text).global_ == expected


@pytest.mark.parametrize(
    "roman,expected",
    [("i", "1"), ("ii", "2"), ("iii", "3"), ("iv", "4"), ("v", "5"), ("vi", "6")],
)
def test_roman_numerals(roman, expected):
    r = extract_birads(f"en faveur d'un adenofibrome : bi-rads {roman}.")
    assert r.global_ == expected



@pytest.mark.parametrize("subclass", ["4a", "4b", "4c"])
def test_birads_four_subclasses(subclass):
    r = extract_birads(f"examen classe acr {subclass} a droite.")
    assert r.right == subclass.upper()
    assert r.left is None



def test_same_side_two_values_is_contradiction():
    r = extract_birads("acr 2 a droite. par ailleurs acr 3 a droite.")
    assert r.contradiction is True
    assert r.right is None

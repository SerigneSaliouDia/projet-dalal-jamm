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


# ---- S5-SA-1 : segmentation + côté le plus proche dans le même segment ----


@pytest.mark.parametrize(
    "text",
    [
        "acr 4 a droit",
        "acr 4 a droite",
        "acr 4 droit",
        "acr 4 droite",
        "acr 4 sein droit",
        "acr 4 du sein droit",
        "masse du sein droit classee acr 4",
        "acr4 droit",
        "acr4a a droit",  # ACR 4A + article, pas ACR 4 + article
        "acr 4a a droit",  # sous-classe 4A + article
    ],
)
def test_droit_droite_and_sein_droit_forms(text):
    r = extract_birads(text)
    assert r.right is not None
    assert r.left is None


def test_side_is_closest_within_same_segment():
    r = extract_birads("a droite masse acr 1 a gauche")
    assert r.left == "1"  # `a gauche` après ACR est plus proche que `a droite` avant
    assert r.right is None
    assert r.contradiction is False

    r = extract_birads("a droite acr 1 masse a gauche")
    assert r.right == "1"  # `a droite` avant ACR devient le côté le plus proche
    assert r.left is None


def test_side_outside_segment_is_not_used():
    r = extract_birads("acr 1. acr 2. acr 3 a droite")
    assert r.global_ == "1"
    assert r.right == "3"  # `a droite` appartient au segment de ACR 3
    assert r.left is None
    assert r.right != "1" and r.left != "1"


def test_same_side_conflict_is_flagged_and_original_value_not_chosen():
    r = extract_birads("acr 2 a droite. acr 3 droit. acr 4 a droite. acr 1 a gauche")
    assert r.contradiction is True
    assert r.right is None  # 2 / 3 / 4 divergents : rien choisi en silence
    assert r.left == "1"
    assert r.note
    assert "droite" in r.note


def test_repeated_same_side_and_same_value_is_not_contradiction():
    r = extract_birads("acr 2 a droite. acr 2 droit.")
    assert r.right == "2"
    assert r.contradiction is False
    assert r.note is None


# ---- S5-SA-2 : droit/droite/sein droit, romains, 4A-4C, caractères parasites ----


@pytest.mark.parametrize("subclass", ["4a", "4b", "4c", "4A", "4B", "4C"])
def test_four_subclasses_attached_or_separate_keyword_punctuation(subclass):
    for text in [f"acr {subclass}", f"acr{subclass}", f"acr{subclass}.", f"acr{subclass};"]:
        r = extract_birads(text)
        assert r.global_ == subclass.upper()


@pytest.mark.parametrize(
    "text,expected",
    [
        ("acr i.", "1"),
        ("acr ii,", "2"),
        ("acr iii;", "3"),
        ("acr iv:", "4"),
        ("acr v-", "5"),
        ("acr vi.", "6"),
        ("BI-RADS III.", "3"),
        ("BI-RADS IV;", "4"),
        ("BI-RADS V:", "5"),
        ("BI-RADS VI,", "6"),
    ],
)
def test_roman_numerals_with_parasitic_punctuation(text, expected):
    assert extract_birads(text).global_ == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("ACR1", "1"),
        ("ACR1.", "1"),
        ("ACR1;", "1"),
        ("ACR1-", "1"),
        ("ACR1(", "1"),
        ("ACR1*", "1"),
        ("ACR.4A", "4A"),
        ("ACR:4A", "4A"),
        ("ACR-4A", "4A"),
        ("ACR;4A", "4A"),
        ("ACR,4A", "4A"),
        ("ACR_4A", "4A"),
        ("ACR4A", "4A"),
        ("ACR4a.", "4A"),
        ("ACR4A;", "4A"),
        ("ACR4A-", "4A"),
        ("ACR4A(", "4A"),
        ("ACR4A*", "4A"),
        ("(* ACR4B;)", "4B"),
        ("ACR4C.", "4C"),
        ("BI-RADS4A", "4A"),
        ("BI-RADS-4A", "4A"),
    ],
)
def test_parasitic_characters_around_acr_and_value(text, expected):
    r = extract_birads(text)
    assert r.global_ == expected or r.right == expected or r.left == expected or r.global_ == expected
    # Côté inconnu reste inconnu ; aucune donnée inventée.
    if r.global_ is None:
        assert r.right == expected or r.left == expected
    assert r.contradiction is False


@pytest.mark.parametrize("bilateral", ["bilateral", "bilatéral", "BILATERAL"])
def test_bilateral_accented_and_case_variants(bilateral):
    r = extract_birads(f"acr 2 {bilateral}")
    assert (r.global_, r.right, r.left, r.laterality) == ("2", "2", "2", "bilateral")


def test_bilateral_on_examination_does_not_override_explicit_sides():
    r = extract_birads("mammographie bilaterale. acr 4 a droite et acr 2 a gauche")
    assert r.right == "4"
    assert r.left == "2"
    assert r.global_ is None
    assert r.laterality == "asymetrique"
    assert r.contradiction is False

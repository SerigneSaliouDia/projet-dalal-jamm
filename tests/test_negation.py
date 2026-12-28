"""Banc de tests de la négation. Cas issus de l'audit du notebook initial.

Quand vous implémentez `extract_sign_state`, retirez le marqueur xfail.
États : 1 = présent, 0 = absence explicitement écrite, None = non mentionné.
"""

import pytest

from dalal_jamm.reports.negation import extract_sign_state

CASES = [
    ("absence d'asymetrie de densite", ["asymetrie"], 0),
    ("pas d'asymetrie de densite", ["asymetrie"], 0),
    ("sans asymetrie", ["asymetrie"], 0),
    ("asymetrie focale de densite", ["asymetrie"], 1),
    ("presence d'une asymetrie de densite", ["asymetrie"], 1),
    ("asymetrie de densite predominant en retro areolaire", ["asymetrie"], 1),
    ("mise en evidence d'une asymetrie focale de densite", ["asymetrie"], 1),
    # négation en liste (faux positif de l'ancien notebook)
    ("pas de masse, de distorsion architecturale ou d'asymetrie de densite", ["asymetrie"], 0),
    ("pas de masse, de distorsion architecturale ou d'asymetrie de densite", ["masse"], 0),
    # présence + négation dans la même phrase (faux négatifs de l'ancien notebook)
    ("presence d'une masse spiculee associee a des microcalcifications, "
     "sans distorsion architecturale", ["masse"], 1),
    ("presence d'une masse spiculee associee a des microcalcifications, "
     "sans distorsion architecturale", ["calcification"], 1),
    ("presence d'une masse spiculee associee a des microcalcifications, "
     "sans distorsion architecturale", ["distorsion"], 0),
    # négation QUALIFIÉE : « absence de masse suspecte » n'exclut pas toute masse (rapports réels, S2)
    ("absence de masse suspecte", ["masse"], None),
    ("absence de masse evidente", ["masse"], None),
    # « absence de calcifications vasculaires » n'exclut pas les autres calcifications
    ("absence de calcifications vasculaires", ["calcification"], None),
    # --- vrais exemples anonymisés : formulations rencontrées dans les rapports, sans donnée patiente ---
    ("Absence de masse suspecte.", ["masse"], None),  # négation QUALIFIÉE, pas absence totale
    ("Absence de masse évidente.", ["masse"], None),  # idem
    ("Absence de calcifications vasculaires.", ["calcification"], None),  # catégorie vasculaire seulement
    ("Aires ganglionnaires : libres.", ["adenopathie"], 0),  # absence explicite sans mot de négation
    # non mentionné
    ("aspect normal du revetement cutane et du mamelon", ["masse"], None),
    ("Aspect normal du revêtement cutané et du mamelon.", ["masse"], None),  # formulation accentuée réelle
]


@pytest.mark.parametrize("text,terms,expected", CASES)
def test_sign_state(text, terms, expected):
    assert extract_sign_state(text, terms) == expected


# ---- S6-SA-2 : « sans … mais présence de … », propositions multiples ----


@pytest.mark.parametrize(
    "text,term,expected",
    [
        ("sans masse mais presence de calcifications", "masse", 0),
        ("sans masse mais presence de calcifications", "calcification", 1),
        ("absence de masse et de calcification, mais presence de distorsion", "masse", 0),
        ("absence de masse et de calcification, mais presence de distorsion", "calcification", 0),
        ("absence de masse et de calcification, mais presence de distorsion", "distorsion", 1),
        ("pas de masse ni de calcification", "masse", 0),
        ("pas de masse ni de calcification", "calcification", 0),
        ("absence de masse, presence de calcifications", "masse", 0),
        ("absence de masse, presence de calcifications", "calcification", 1),
        ("absence de masse, calcifications suspectes", "masse", 0),
        ("absence de masse, calcifications suspectes", "calcification", 1),
        ("absence de masse et calcification suspecte", "calcification", 1),
        ("il n'y a pas de masse", "masse", 0),
        ("masse absente", "masse", 0),
        ("masse non retrouvee", "masse", 0),
        ("presence d'une masse sans calcification associee", "masse", 1),
        ("presence d'une masse sans calcification associee", "calcification", 0),
        ("absence de masse suspecte mais calcification suspecte", "masse", None),
        ("absence de masse suspecte mais calcification suspecte", "calcification", 1),
        ("aspect normal du revetement cutane et du mamelon", "masse", None),
        ("aires ganglionnaires : libres", "adenopathie", 0),
        ("adenopathie non retrouvee", "adenopathie", 0),
    ],
)
def test_negation_scope_between_propositions(text, term, expected):
    assert extract_sign_state(text, [term]) == expected


def test_multiple_terms_positive_wins_over_negative():
    assert extract_sign_state("pas de nodule mais presence de masse", ["masse", "nodule"]) == 1

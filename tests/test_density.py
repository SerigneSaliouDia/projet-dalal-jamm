import pytest

from dalal_jamm.reports.density import extract_density

XF = pytest.mark.xfail(raises=NotImplementedError, reason="Sprint 5 (S5-MA-2)")


@XF
@pytest.mark.parametrize("section,expected", [
    ("densite mammaire de type c selon birads.", "C"),
    ("densite mammaire de type a selon birads.", "A"),
    ("aspect normal du revetement cutane.", None),
])
def test_density_per_side(section, expected):
    assert extract_density(section) == expected


@XF
def test_density_can_differ_between_sides():
    right = extract_density("sein droit : densite mammaire de type d selon birads.")
    left = extract_density("sein gauche : densite mammaire de type b selon birads.")
    assert (right, left) == ("D", "B")

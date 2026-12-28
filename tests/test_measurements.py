import pytest

from dalal_jamm.reports.measurements import extract_dimensions, extract_location


@pytest.mark.parametrize(
    "text,expected",
    [
        ("formation de 15 x 11 mm", (15.0, 11.0, None, "mm")),
        ("mesurant 6 x 4,5 x 3 mm", (6.0, 4.5, 3.0, "mm")),
        ("lésion de 1,5 x 0,8 cm", (15.0, 8.0, None, "cm")),
        ("grand axe de 4 mm", (4.0, None, None, "mm")),
    ],
)
def test_extract_dimensions_with_explicit_units(text, expected):
    dimension = extract_dimensions(text)[0]
    assert (
        dimension["longueur_mm"],
        dimension["largeur_mm"],
        dimension["profondeur_mm"],
        dimension["unite_source"],
    ) == expected


def test_dimension_preserves_original_form_and_does_not_infer_unit():
    assert extract_dimensions("15 x 11") == []
    assert extract_dimensions("mesurant 6 x 4,5 mm")[0]["brut"] == "6 x 4,5 mm"


def test_distance_from_nipple_is_not_returned_as_lesion_dimension():
    assert extract_dimensions("à 2 cm du mamelon") == []


def test_extract_location_normalizes_quadrant_hour_and_distance():
    assert extract_location(
        "Formation du quadrant supéro-externe, à 10 h et à 2 cm du mamelon."
    ) == {
        "quadrant": "QSE",
        "heure": "10h",
        "distance_mamelon_cm": 2.0,
    }


@pytest.mark.parametrize(
    "text,quadrant",
    [
        ("quadrant inféro-externe", "QIE"),
        ("quadrant supéro-interne", "QSI"),
        ("quadrant inféro-interne", "QII"),
        ("QSE", "QSE"),
    ],
)
def test_extracts_each_quadrant(text, quadrant):
    assert extract_location(text)["quadrant"] == quadrant


def test_distance_is_normalized_to_cm_and_invalid_hour_is_ignored():
    result = extract_location("à 13 h et à 5 mm au mamelon")
    assert result["heure"] is None
    assert result["distance_mamelon_cm"] == 0.5


def test_missing_location_fields_are_none():
    assert extract_location("") == {
        "quadrant": None,
        "heure": None,
        "distance_mamelon_cm": None,
    }

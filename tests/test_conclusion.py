import pytest

from dalal_jamm.reports.conclusion import extract_conclusion

TEXT = (
    "CONCLUSION :\nFormation isoéchogène hétérogène avec des calcifications mesurant 15 x 11 mm "
    "en faveur d'un adénofibrome : BI-RADS III.\nSurveillance dans 06 mois."
)


def test_conclusion_keeps_original_text():
    conclusion, _ = extract_conclusion(TEXT)
    assert "adénofibrome" in conclusion      # accents conservés
    assert "BI-RADS III" in conclusion       # casse conservée


def test_recommendation_extracted_without_destroying_conclusion():
    conclusion, reco = extract_conclusion(TEXT)
    assert reco == "Surveillance dans 06 mois"
    assert "Surveillance dans 06 mois" in conclusion


def test_multiple_recommendations_are_kept():
    text = "CONCLUSION : Nodule ACR 3. Surveillance dans 06 mois. Intérêt d'une biopsie si augmentation."
    _, reco = extract_conclusion(text)
    assert "Surveillance dans 06 mois" in reco and "biopsie" in reco


def test_no_conclusion_returns_none():
    conclusion, reco = extract_conclusion("Sein droit : pas de masse.")
    assert conclusion is None
    assert reco is None


def test_conclusion_without_recommendation():
    text = "CONCLUSION : Mammographie normale. ACR 1 bilatéral."
    conclusion, reco = extract_conclusion(text)
    assert conclusion is not None
    assert reco is None

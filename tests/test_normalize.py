from dalal_jamm.reports.normalize import normalize


def test_normalize_lowercases_removes_accents_and_unifies_apostrophes_and_spaces():
    original = "Présence d’une\u00a0ASYMÉTRIE   de densité\névidente"
    snapshot = original

    assert normalize(original) == "presence d'une asymetrie de densite evidente"
    assert original == snapshot  # recherche sur le normalisé, stockage sur l'original


def test_normalize_unifies_apostrophe_variants_and_keeps_punctuation():
    assert normalize("L’Asymétrie D’appui") == "l'asymetrie d'appui"
    assert normalize("L‘Asymétrie d‘appui") == "l'asymetrie d'appui"
    assert normalize("LʼAsymétrie dʼappui") == "l'asymetrie d'appui"
    assert normalize("L`Asymétrie d´appui") == "l'asymetrie d'appui"
    assert normalize("ACR 4A ; sein droit") == "acr 4a ; sein droit"


def test_normalize_handles_french_ligatures_and_accents():
    assert normalize("ŒDÈME / œdème") == "oedeme / oedeme"
    assert normalize("FRÉNULUM") == "frenulum"


def test_normalize_unifies_all_whitespace_and_strips_edges():
    assert normalize("  Aires\t ganglionnaires\u202f:\xa0libres.\n") == "aires ganglionnaires : libres."
    assert normalize(" \n\t\u00a0 ") == ""


def test_search_on_normalized_returns_original_text():
    originals = [
        "Aires ganglionnaires : libres.",
        "Présence d’une ASYMÉTRIE.",
        "Conclusion : ACR 2.",
    ]
    query = "presence d'une asymetrie"

    matches = [original for original in originals if normalize(query) in normalize(original)]

    assert matches == ["Présence d’une ASYMÉTRIE."]
    assert originals[1] == "Présence d’une ASYMÉTRIE."

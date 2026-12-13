from scripts.audit_birads import _conclusion_text, audit_report, build_radiologist_review


def test_audit_accepts_different_values_for_each_side():
    assert audit_report("R0001", "ACR 4 à droite et BI-RADS 2 à gauche.") is None


def test_audit_marks_different_values_for_the_same_side():
    candidate = audit_report("R0002", "ACR 2 à droite puis ACR 3 à droite.")

    assert candidate == {
        "report_id": "R0002",
        "reasons": "valeurs_divergentes_meme_cote",
        "birads_values": "2;3",
        "mention_count": "2",
    }


def test_audit_ignores_single_clear_birads_value():
    assert audit_report("R0003", "BI-RADS 2.") is None


def test_audit_parses_accents_and_roman_values():
    candidate = audit_report(
        "R0004",
        "ACR classée IV à gauche, puis BI-RADS 2 à droite et ACR 3 à droite.",
    )

    assert candidate is not None
    assert candidate["birads_values"] == "4;2;3"


def test_audit_marks_multiple_values_without_laterality():
    candidate = audit_report("R0005", "ACR 2, puis BI-RADS 3.")

    assert candidate is not None
    assert candidate["reasons"] == "valeurs_multiples_lateralite_ambigue"


def test_audit_reads_a_value_after_laterality_and_classification_words():
    candidate = audit_report(
        "R0007",
        "ACR du sein droit classé en 4A; ACR 3 à droite.",
    )

    assert candidate is not None
    assert candidate["birads_values"] == "4A;3"
    assert candidate["reasons"] == "valeurs_divergentes_meme_cote"


def test_audit_accepts_category_zero():
    candidate = audit_report("R0008", "BI-RADS : catégorie 0; ACR 2 à gauche.")

    assert candidate is not None
    assert candidate["birads_values"] == "0;2"
    assert candidate["reasons"] == "valeurs_multiples_lateralite_ambigue"


def test_unreadable_mention_is_not_assigned_the_next_mentions_value():
    candidate = audit_report(
        "R0009",
        "ACR pour le sein droit sans valeur; BI-RADS 4 à gauche.",
    )

    assert candidate is not None
    assert candidate["reasons"] == "mention_sans_valeur_lisible"
    assert candidate["birads_values"] == "4"


def test_birads_mention_without_a_category_stays_flagged():
    candidate = audit_report("R0010", "BI-RADS : cotation non disponible.")

    assert candidate is not None
    assert candidate["reasons"] == "mention_sans_valeur_lisible"
    assert candidate["birads_values"] == ""


def test_audit_uses_only_the_conclusion_not_indication_or_density():
    report = (
        "Indication clinique : ACR 3 antérieur.\n"
        "Densité mammaire de type B selon BI-RADS.\n"
        "CONCLUSION :\nACR 1 à gauche et ACR 3 à droite.\n"
        "Dr Exemple\nRadiologue"
    )

    conclusion = _conclusion_text(report)

    assert conclusion == "ACR 1 à gauche et ACR 3 à droite."
    assert audit_report("R0006", conclusion) is None


def test_radiologist_review_table_contains_questions_without_report_text_or_values():
    candidate = audit_report("R0011", "BI-RADS : cotation non disponible.")

    review = build_radiologist_review([candidate])

    assert review == [
        {
            "report_id": "R0011",
            "reason": "mention_sans_valeur_lisible",
            "question": (
                "Confirmer si la conclusion contient une valeur BI-RADS explicite "
                "et sa latéralité."
            ),
            "validation_status": "à valider",
        }
    ]

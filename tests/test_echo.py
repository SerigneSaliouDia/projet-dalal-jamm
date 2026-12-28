from dalal_jamm.reports.echo import extract_echo


def test_kyste_droit_avec_dimensions_et_caracteristiques():
    texte = (
        "Sein droit : kyste simple anéchogène homogène aux contours réguliers "
        "mesurant 8 x 6 mm."
    )
    resultat = extract_echo(texte)

    assert resultat["gauche"] == []
    assert resultat["bilateral"] == []
    assert len(resultat["droit"]) == 1

    lesion = resultat["droit"][0]
    assert lesion["type"] == "kyste"
    assert lesion["cote"] == "droit"
    # La description garde le texte original (accents conservés).
    assert "anéchogène" in lesion["description"]
    assert lesion["caracteristiques"]["echogenicite"] == "anechogene"
    assert lesion["caracteristiques"]["homogeneite"] == "homogene"
    assert "reguliers" in lesion["caracteristiques"]["contours"]
    assert lesion["dimensions"][0]["longueur_mm"] == 8.0
    assert lesion["dimensions"][0]["largeur_mm"] == 6.0


def test_galactocele_gauche_en_retro_areolaire():
    resultat = extract_echo(
        "Sein gauche : galactocèle de 7 x 10 mm en rétro-aréolaire."
    )

    assert resultat["droit"] == []
    assert len(resultat["gauche"]) == 1
    lesion = resultat["gauche"][0]
    assert lesion["type"] == "galactocele"
    assert "galactocèle" in lesion["description"]
    assert lesion["localisation"]["region"] == "retro_areolaire"
    assert lesion["dimensions"][0]["longueur_mm"] == 7.0
    assert lesion["dimensions"][0]["largeur_mm"] == 10.0


def test_ectasie_canalaire_n_est_pas_un_kyste():
    resultat = extract_echo(
        "Sein gauche : ectasie canalaire de 2,3 mm sans matériel endoluminal."
    )

    lesion = resultat["gauche"][0]
    assert lesion["type"] == "ectasie_canalaire"
    assert lesion["type"] != "kyste"
    assert lesion["caracteristiques"]["materiel_endoluminal"] is False
    assert lesion["dimensions"][0]["longueur_mm"] == 2.3


def test_dilatation_canalaire_bilaterale():
    resultat = extract_echo("Dilatation canalaire bilatérale en rétro-aréolaire.")

    assert len(resultat["bilateral"]) == 1
    lesion = resultat["bilateral"][0]
    assert lesion["type"] == "ectasie_canalaire"
    assert lesion["cote"] == "bilateral"


def test_formation_reste_une_formation_et_non_un_kyste():
    resultat = extract_echo(
        "Sein droit : formation hypoéchogène hétérogène aux contours irréguliers "
        "mesurant 21 x 19 mm."
    )

    lesion = resultat["droit"][0]
    assert lesion["type"] == "formation"
    assert lesion["type"] != "kyste"
    assert lesion["caracteristiques"]["echogenicite"] == "hypoechogene"
    assert lesion["caracteristiques"]["homogeneite"] == "heterogene"
    assert "irreguliers" in lesion["caracteristiques"]["contours"]
    assert lesion["dimensions"][0]["longueur_mm"] == 21.0
    assert lesion["dimensions"][0]["largeur_mm"] == 19.0


def test_formation_kystique_garde_l_aspect_kystique_sans_devenir_kyste():
    resultat = extract_echo("Formation kystique sans latéralité précisée.")

    assert len(resultat["non_lateralise"]) == 1
    lesion = resultat["non_lateralise"][0]
    assert lesion["type"] == "formation"
    assert lesion["caracteristiques"]["aspect_kystique"] is True


def test_adenopathie_axillaire_gauche():
    resultat = extract_echo(
        "Sein gauche : adénopathie axillaire homolatérale de 4 mm de petit axe."
    )

    assert resultat["droit"] == []
    lesion = resultat["gauche"][0]
    assert lesion["type"] == "adenopathie"
    assert "adénopathie" in lesion["description"]
    assert lesion["localisation"]["region"] == "axillaire"
    assert lesion["dimensions"][0]["longueur_mm"] == 4.0


def test_localisation_quadrant_heure_distance_et_plusieurs_lesions_par_cote():
    texte = (
        "Sein droit : kyste simple anéchogène de 8 x 6 mm.\n"
        "Sein droit : formation hypoéchogène de 12 mm au quadrant supéro-externe, "
        "à 10 h et à 2 cm du mamelon.\n"
        "Présence de plusieurs kystes bilatéraux anéchogènes.\n"
        "Adénopathie axillaire gauche de 4 mm."
    )
    resultat = extract_echo(texte)

    assert len(resultat["droit"]) == 2
    formation = resultat["droit"][1]
    assert formation["type"] == "formation"
    assert formation["localisation"]["quadrant"] == "QSE"
    assert formation["localisation"]["heure"] == "10h"
    assert formation["localisation"]["distance_mamelon_cm"] == 2.0
    assert len(resultat["bilateral"]) == 1
    assert len(resultat["gauche"]) == 1


def test_negations_ne_produisent_pas_de_lesion():
    texte = (
        "Absence de masse ou de syndrome de masse.\n"
        "La formation nodulaire décrite au sein droit n'est pas objectivée à l'échographie.\n"
        "Sein gauche : absence de kyste.\n"
        "Sans particularité."
    )
    resultat = extract_echo(texte)

    assert resultat == {
        "droit": [],
        "gauche": [],
        "bilateral": [],
        "non_lateralise": [],
    }


def test_texte_vide():
    assert extract_echo("") == {
        "droit": [],
        "gauche": [],
        "bilateral": [],
        "non_lateralise": [],
    }

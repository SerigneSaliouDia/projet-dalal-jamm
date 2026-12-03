# Étude de l'association rapports ↔ examens (sprint 3)

> À compléter avec les sorties locales de S3-SA et S3-MA. Ne pas ajouter de nom, de texte
> médical, de chemin contenant une identité, ni d'identifiant directement ré-identifiant dans Git.
> Les valeurs ci-dessous sont des champs à renseigner, pas des résultats mesurés.

## 1. Identifiants disponibles

### DICOM

L'inventaire DICOM expose les champs suivants pour l'étude d'association :

| Champ | Sens | Résultat / taux de remplissage |
|---|---|---|
| `ident_patient_name` | Nom patient de l'en-tête DICOM | À mesurer |
| `ident_patient_id` | Identifiant patient DICOM | À mesurer |
| `ident_accession` | Numéro d'accès | À mesurer |
| `study_date` | Date de l'étude | À mesurer |
| `study_uid` | Identifiant d'étude DICOM | À mesurer |

Calculer le taux de remplissage sur les en-têtes DICOM exploitables, en indiquant le
dénominateur et le nombre de valeurs distinctes. Les colonnes `ident_*` sont sensibles :
garder les valeurs brutes dans les données locales privées uniquement.

### Rapports

Les champs disponibles côté rapport et leur taux de remplissage sont à documenter après
S3-SA-1. Préciser séparément la source (nom de fichier ou contenu du document), le format
et la méthode d'extraction. Ne pas supposer que le nom ou la date du fichier correspond
au nom ou à la date d'examen dans le document.

| Champ extrait | Source | Résultat / taux de remplissage |
|---|---|---|
| Identifiant pseudonymisé du rapport (`report_id`) | À confirmer avec S3-SA-1 | À mesurer |
| Nom extrait | À confirmer avec S3-SA-1 | À mesurer |
| Date extraite | À confirmer avec S3-SA-1 | À mesurer |

## 2. Méthode d'association

Documenter ici la méthode livrée par S3-MA :

- Champs utilisés : à confirmer.
- Normalisation des noms et des dates : à confirmer.
- Seuil de correspondance approchée : à confirmer.
- Règle de décision : une association non démontrée ou sous le seuil reste non associée.
- Version et date des fichiers locaux utilisés : à renseigner sans inclure de chemin privé.

Le rapport de couverture attend des inventaires complets d'identifiants et une table de liens
avec une ligne par paire retenue (`report_id`, `exam_id`). Les identifiants doivent être
pseudonymisés avant tout export hors de l'espace de travail privé.

```python
import pandas as pd
from dalal_jamm.linking.coverage import coverage_report, sample_matches_for_review

matches = pd.read_csv("chemin_local/matches.csv")
reports = pd.read_csv("chemin_local/reports.csv")
exams = pd.read_csv("chemin_local/exams.csv")

coverage = coverage_report(
    matches,
    report_ids=reports["report_id"],
    exam_ids=exams["exam_id"],
)

review_sheet = sample_matches_for_review(matches, sample_size=30, random_state=42)
review_sheet.to_csv("chemin_local/review_sample.csv", index=False)
```

Adapter les chemins et les noms de colonnes aux sorties réellement convenues. Ne pas
committer les fichiers CSV contenant des données patient.

## 3. Relecture manuelle de 30 correspondances (S3-BA-2)

`sample_matches_for_review` retire les doublons, tire au plus 30 paires de façon reproductible
et ajoute les colonnes vides `review_verdict` et `review_notes`. Si moins de 30 paires sont
disponibles, consigner le nombre réel et la raison ; ne pas dupliquer de paires pour atteindre
30. Garder la feuille dans un emplacement local privé.

Pour chaque paire, vérifier localement les éléments de preuve utiles (identifiants et dates
selon les règles établies par S3-SA et S3-MA), puis attribuer un verdict :

| Verdict | Signification |
|---|---|
| Correcte | Les éléments de preuve confirment l'association |
| Incorrecte | Les éléments de preuve contredisent l'association |
| Incertaine | Les éléments disponibles ne permettent pas de conclure |

Consigner les verdicts et la justification dans un fichier de travail local privé. Dans ce
document versionné, ne rapporter que les totaux agrégés :

| Résultat de la relecture | Nombre |
|---|---:|
| Paires examinées | À renseigner |
| Correctes | À renseigner |
| Incorrectes | À renseigner |
| Incertaines | À renseigner |

## 4. Résultats de couverture (S3-BA-1)

Reporter les résultats de `coverage_report` et vérifier qu'ils utilisent les inventaires
complets, pas seulement les identifiants présents dans la table de liens.

| Mesure | Nombre |
|---|---:|
| Rapports dans l'inventaire | À renseigner |
| Examens dans l'inventaire | À renseigner |
| Liens retenus distincts | À renseigner |
| Rapports sans examen | À renseigner |
| Examens sans rapport | À renseigner |
| Rapports liés à plusieurs examens | À renseigner |
| Examens liés à plusieurs rapports | À renseigner |

Décrire les cas multiples ou ambigus de façon agrégée. Les listes d'identifiants retournées par
le code sont destinées à l'analyse locale et ne doivent pas être copiées dans ce document.

## 5. Conclusion et décision

À compléter après les mesures et la relecture : limites observées, risques d'erreur,
conséquences sur la constitution du jeu de données et décision proposée pour l'ADR-001.
Ne pas conclure sur la fiabilité globale avant d'avoir renseigné les résultats ci-dessus.

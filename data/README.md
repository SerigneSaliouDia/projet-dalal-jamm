# Dossier `data/` (non versionné)

**Rien de ce dossier, à part ce fichier, n'est suivi par Git.** Les DICOM et les comptes rendus sont
des données de santé identifiantes (voir `CONFIDENTIALITE.md`).

## Organisation locale conseillée

```
data/
├── raw/
│   ├── dicom/        <- fichiers .IMA / .dcm (lecture seule, jamais modifiés)
│   └── reports/      <- comptes rendus .docx (lecture seule)
├── interim/          <- résultats intermédiaires (inventaires, texte extrait)
├── processed/        <- tableaux structurés, dataset final (avec exam_id uniquement)
├── private/          <- table exam_id <-> identité, SEULEMENT ici, jamais partagée
└── outputs/          <- figures, résultats, modèles
```

Les dossiers `interim/`, `processed/`, `private/` et `outputs/` sont créés par
`dalal_jamm.config.ensure_dirs()`.
L'audit BI-RADS (`scripts/audit_birads.py`) lit directement les DOCX définis par `DALAL_REPORTS_DIR`
(par défaut `raw/reports`). Il écrit `interim/birads_audit.csv` avec des identifiants synthétiques,
sans texte de rapport ni nom de patiente, ainsi que `interim/birads_radiologist_review.csv` pour
la validation des cas ambigus. La correspondance avec les fichiers sources est conservée localement
dans `private/birads_audit_lookup.csv`. Ces fichiers restent hors Git.

L'instantané des signes (`scripts/audit_signs.py`) écrit `interim/signs_snapshot.csv` avec des
identifiants synthétiques et les états extraits uniquement, sans texte source ni phrase d'évidence.
Il sert de référence future : en l'absence d'un ancien extracteur ou de ses résultats, ce n'est pas
une comparaison de non-régression historique et cela ne valide pas la justesse clinique des états.

## Si vos données sont ailleurs (ex. `C:\MAMMO`)

Ne les déplacez pas : indiquez leur emplacement avec des variables d'environnement (voir `.env.example`),
par exemple `DALAL_REPORTS_DIR=C:\MAMMO\rapport`.

## Où récupérer les données

Auprès de Saliou, via le canal partagé convenu entre vous (à décrire ici sans mettre de lien public).

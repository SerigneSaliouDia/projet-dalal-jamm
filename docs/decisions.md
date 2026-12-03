# Journal des décisions (ADR)

Format : une entrée par décision, jamais supprimée (on ajoute une entrée qui la remplace).

---
## ADR-000 — Aucune donnée patiente dans Git
- **Statut** : acceptée
- **Contexte** : DICOM et comptes rendus identifiants.
- **Décision** : les données restent en local ; le dépôt ne contient que code, tests, docs et données fictives.
- **Conséquences** : variables d'environnement `DALAL_*`, `.gitignore` strict, test automatique.

---
## ADR-001 — Association rapports ↔ examens
- **Statut** : partielle (sprint 3)
- **Décision** : l'association est possible par nom de patient + date d'étude, mais pas à 100 %.
- **Identifiants DICOM disponibles** :
  - `PatientName` : 100 % (2254/2254)
  - `PatientID` : 100 % (2254/2254)
  - `StudyDate` : 100 % (2254/2254)
  - `AccessionNumber` : 0 % (aucun numéro d'accès)
  - `StudyInstanceUID` : 100 %
- **Identifiants rapport** : nom et date extraits du texte par regex (S3-SA-1).
- **Écarts constatés** (sur 283 fichiers, 285 avec fichiers temporaires) :
  - 255 noms concordants entre fichier et document
  - 28 écarts (fautes, noms différents, fichiers multi-rapports)
  - 4 fichiers contiennent plusieurs rapports (14 rapports au total)
  - 2 fichiers temporaires Word (`~$...`) ignorés
- **Clé d'association** : nom normalisé + date. Correspondance exacte puis approchée (seuil 0.85).
- **Limite** : sans numéro d'accès, les homonymes à la même date ne sont pas différenciables.
- **Conséquences** : les cas non associés (sous le seuil) restent NON associés — jamais d'association automatique non fiable.

---
## ADR-002 — Tâches de modélisation retenues
- **Statut** : à décider (sprint 10)
- **Options** : classification bénin/suspect par sein ; signes multi-label ; BI-RADS regroupé ; autres.
- **Éléments** : effectifs par classe, examens complets, qualité de l'annotation.

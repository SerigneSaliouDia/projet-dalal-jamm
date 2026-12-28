# Règles d'extraction

Règles de fond, à respecter dans tout le code et à compléter au fil des sprints.

1. Ne jamais inventer une information absente du rapport.
2. Une absence reste une absence : « absence de masse » ne devient jamais `masse = 1`.
3. « Opacité » n'est pas automatiquement « masse » ; une anomalie échographique n'est pas automatiquement un « kyste ».
4. Conserver le texte original du radiologue dans des champs descriptifs : les variables structurées ne le remplacent pas.
5. BI-RADS : conserver la latéralité ; deux valeurs différentes pour le même côté = contradiction signalée.
6. Un côté n'est jamais déduit du mot « droit » ou « gauche » trouvé ailleurs dans le document.
7. Les recommandations peuvent être dans la conclusion : on les extrait sans modifier la conclusion.
8. Un fichier peut contenir plusieurs comptes rendus : à détecter avant toute extraction.
9. Rechercher sur le texte normalisé, **stocker** le texte original.

## Cas particuliers rencontrés (sprint 2, lecture des 283 fichiers)

Observations faites sur les vrais rapports (sans aucun nom de patiente).

| Observation | Conséquence pour le pipeline |
|---|---|
| **Un même .docx contient plusieurs comptes rendus de patientes différentes** (observé : 4 mammographies et 1 hystérographie dans un fichier de 6095 caractères). Le nom du fichier ne désigne que la première patiente. | L'unité de travail est le **compte rendu**, pas le fichier : `rapport_id` distinct de `fichier`. Découpage avant extraction (S4-MA-2). |
| Des comptes rendus **non mammographiques** figurent dans les fichiers. | Les repérer et les écarter (colonne type d'examen). Ils ne passent pas dans le dataset. |
| Les en-têtes de page sont un **papier à en-tête** (ministère, hôpital, liste des radiologues) : 12 textes distincts pour 279 rapports, dont 3 modèles principaux. Aucune donnée de patiente observée dans les modèles répétés. | Les en-têtes et pieds de page sont **exclus** du texte analysé. |
| L'identité est dans le corps : `Prénom & Nom : … DATE : jj.mm.aa`, puis `Age : N ans`, `Indication clinique : …`, sur des lignes à tabulations. | Extraire nom, date et âge par compte rendu (utile pour l'association avec les images, sprint 3). |
| La densité est parfois **bilatérale** (« Densité : seins de type B ») et parfois par sein. | Le même type pour les deux seins n'est valide que si la formulation est bilatérale. |
| `Aires ganglionnaires : libres.` | Absence **explicite** d'adénopathie sans mot de négation : règle dédiée. |
| **Négation qualifiée** : « Absence de masse suspecte / évidente », « Absence de calcifications vasculaires ». | N'équivaut PAS à « pas de masse » ni « pas de calcification » : la valeur reste vide (non mentionné), la phrase source est conservée. À valider par un radiologue. |
| « Macrocalcification séquellaire » (bénigne) et « calcifications vasculaires » sont des catégories à part. | Ne pas les confondre avec une calcification suspecte. |
| L'**indication clinique** peut citer un ACR antérieur (« sein classé ACR 3 »). | Le BI-RADS du compte rendu est lu **uniquement dans la conclusion**. L'ACR de l'indication est un champ distinct. |
| Formulations de conclusion : `class` (faute), `à droit`, `ACR 1 gauche et ACR 3 droit`, `ACR 2 bilatéral`, `adéno fibrome` (avec espace). | Tests BI-RADS ajoutés ; dictionnaire de termes tolérant aux variantes. |
| Écho : la latéralité est dans la phrase (« … quadrant inféro-externe droit »), pas dans un titre ; dimensions `6 x 4.5 mm`, `4 mm de grand axe`. | Côté déterminé phrase par phrase ; décimales à point acceptées. |

## Règles de calcul de birads_global (S5-MA-3)

Le `birads_global` est la valeur BI-RADS la plus élevée entre les deux seins.

| Situation | birads_global | Exemple |
|---|---|---|
| Valeur bilatérale unique | cette valeur | « ACR 2 bilatéral » → `2` |
| Deux valeurs latéralisées | max(droite, gauche) | ACR 4 droit, ACR 1 gauche → `4` |
| Une seule valeur latéralisée | cette valeur | « ACR 3 à droite » seul → `3` |
| Valeur sans latéralité | cette valeur | « BI-RADS II » seul → `2` |
| Contradiction sur un côté | non calculable | `contradiction = True`, `birads_global = None` |

**Ordre de comparaison** : 0 < 1 < 2 < 3 < 4A < 4B < 4C < 5 < 6.

**Règles strictes** :
- Le BI-RADS est lu **uniquement dans la conclusion** (jamais dans l'indication clinique, qui peut citer un ACR antérieur).
- Deux valeurs différentes pour le **même côté** = contradiction signalée (`contradiction = True`, `note` explicative). Aucune valeur n'est choisie en silence.
- Une valeur n'est **jamais recopiée** sur l'autre côté, sauf mention explicite « bilatéral ».
- Les sous-classes 4A, 4B, 4C sont conservées telles quelles (pas réduites à « 4 »).
- Les chiffres romains (BI-RADS I à VI) sont convertis en chiffres arabes (1 à 6).

## Questions à poser à un radiologue

1. « Aspect normal du revêtement cutané et du mamelon » vaut-il « pas de rétraction mamelonnaire » ?
2. « Absence de masse suspecte » : le radiologue exclut-il toute masse ou seulement les masses suspectes ?
3. Un « ganglion intra-mammaire » compte-t-il comme adénopathie ?
4. « Formation kystique » à l'écho équivaut-elle à un kyste ?

## Règles des signes radiologiques à trois états (Sprint 6)

Chaque signe est extrait séparément pour le sein droit, le sein gauche et, uniquement si le
rapport l'indique explicitement, pour les deux seins.

| État | Valeur | Condition |
|---|---:|---|
| Présent | `1` | Une formulation positive attribue clairement le signe au côté. |
| Absent | `0` | Une négation explicite porte sur le signe concerné ou une formulation équivalente comme « aires ganglionnaires libres ». |
| Non mentionné | `null` | Le signe n'est pas cité ou la négation ne porte que sur une sous-catégorie, par exemple « suspecte », « évidente » ou « vasculaire ». |

Règles générales :
- Chaque valeur structurée conserve dans `evidence_<signe>_<côté>` la phrase originale déclenchante.
- Une négation en liste couvre les termes coordonnés : « pas de masse, de distorsion ou d'asymétrie ».
- Une négation associée à « mais » ou à une nouvelle proposition ne remet pas en présence les signes présents
  dans une proposition indépendante.
- « Avec présence de » exprime la présence du signe désigné, même si une autre proposition est négative.
- Une négation qualifiée reste `null` tant qu'elle ne peut pas être comprise comme une négation totale du signe.
- « Opacité » n'est pas automatiquement une masse.
- « Ganglion », « aire ganglionnaire » ou « ganglionnaire » ne devient une adénopathie que selon la
  formulation et la latéralité explicites.
- Aucun signe n'est recopié d'un côté vers l'autre.

## Termes ambigus à faire valider par un radiologue (Sprint 6)

| Terme | Question | Traitement provisoire |
|---|---|---|
| Opacité | S'agit-il d'une masse, d'une zone asymétrique ou d'une autre anomalie ? | Ne pas classer automatiquement comme masse. |
| Masse évidente / suspecte | La négation exclut-elle toutes les masses ou seulement une catégorie ? | Valeur `null` pour la négation qualifiée. |
| Ganglion / ganglionnaire / aire ganglionnaire | Quand faut-il retourner `adénopathie = 1` ou `0` ? | Présence = `1` ; « aires libres » = `0` ; terme anatomique isolé = `null` si ambigu. |
| Plage / plage dense | Est-ce une asymétrie, une opacité ou une simple densité normale ? | Ne pas déduire un signe sans confirmation du contexte. |
| Dystrophie / rétention / contour irrégulier | S'agit-il d'un signe exploitable distinct ou d'une description de masse / distorsion ? | Ne pas fusionner automatiquement dans un autre signe. |
| Calcification vasculaire / séquellaire | Une telle mention doit-elle compter comme calcification présente ou comme absence de calcification suspecte ? | Catégorie à part ; valeur `null` pour la négation globale. |

## Dimensions et localisation (Sprint 7)

- Les dimensions ne sont extraites que si une unité `mm` ou `cm` est écrite. Une suite de nombres sans
  unité n'est pas interprétée.
- Les dimensions sont converties en millimètres (`longueur_mm`, `largeur_mm`, `profondeur_mm`) et la
  forme d'origine ainsi que l'unité source restent disponibles (`brut`, `unite_source`). Une dimension
  unique ne renseigne que `longueur_mm`.
- Une distance explicitement donnée « du/au mamelon » appartient à la localisation, pas aux dimensions
  de la lésion ; `distance_mamelon_cm` est normalisée en centimètres.
- Les quadrants explicitement nommés sont normalisés en `QSE`, `QIE`, `QSI` ou `QII`. L'heure est
  retournée sous la forme `3h` à `12h`, uniquement pour une valeur écrite entre 1 et 12.
- Les champs absents restent `None`. Ces fonctions n'attribuent pas de latéralité.

### Formulations relevées sur le corpus local (S7-BA-3)

Un balayage de 283 fichiers DOCX a isolé 292 comptes rendus mammographiques. Le relevé ci-dessous
compte les occurrences de motifs médicaux prédéfinis ; il ne conserve ni texte brut, ni identité, ni
identifiant de compte rendu. Les nombres sont des occurrences, pas des comptes rendus uniques.

| Formulation ou motif | Occurrences | Conséquence pour l'extraction |
|---|---:|---|
| « quadrant supéro-externe » | 113 | Normalisé en `QSE`. |
| « quadrant inféro-externe » | 19 | Normalisé en `QIE`. |
| « quadrant supéro-interne » / « quadrant inféro-interne » | 17 / 17 | Normalisés en `QSI` / `QII`. |
| « union des quadrants … » | 47 | Localisation plus large qu'un quadrant unique ; reste non classée dans les quatre quadrants simples. |
| « rétro-aréolaire » | 45 | Région distincte d'un quadrant ; ne pas convertir en quadrant. |
| « péri-aréolaire » | 1 | Formulation rare ; conservée comme région non classée par l'extracteur actuel. |
| Repère horaire écrit avec `h` | 47 | Normalisé en heure `1h` à `12h` si valide. |
| Mention de « grand axe » / « petit axe » | 53 / 35 | La mesure chiffrée et son unité sont extraites ; l'axe décrit n'est pas inféré. |
| « mesurant » | 49 | Introduit souvent une mesure ; la valeur n'est retenue qu'avec unité explicite. |
| Dimensions avec `x` et unité | 144 | Dimensions extraites et converties en millimètres ; la chaîne source reste disponible. |
| Décimales avec point avant `mm` / `cm` | 71 | Le point décimal est pris en charge. |

Ce relevé est limité aux motifs listés et ne constitue pas un audit exhaustif des formulations du corpus.

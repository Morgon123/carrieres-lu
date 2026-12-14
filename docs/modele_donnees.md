# Modèle de données

## Périmètre et principes (14 décembre 2026)

Fonctionnaires communaux relevant du régime actuel. Les six groupes de traitement communiqués sont A1, A2, B1, C1, C2 et C2bis. L'utilisateur a confirmé que les sous-groupes d'un même groupe sont traités de manière identique pour ce projet; aucun identifiant de sous-groupe n'est donc nécessaire. Chaque groupe comprend une succession de grades répartis en niveau général puis supérieur. Un même numéro de grade peut avoir une structure différente selon le groupe : allongements ou remplacement d'un échelon notamment.

La structure effective de chaque groupe sera saisie intégralement, sans héritage d'un grade standard ni application d'exceptions lors du calcul. La duplication limitée des échelons communs est volontaire. Le schéma ci-dessous est une proposition technique basée sur les indications métier; les premières valeurs A1 ont été transcrites de l'exemple fourni par l'utilisateur, sans vérification indépendante des textes légaux.

## Fichiers
CSV UTF-8, séparateur point-virgule; dates ISO AAAA-MM-JJ si nécessaires. Une cellule vide n'implique pas zéro.

| Fichier | Colonnes | Clé |
|---|---|---|
| carrieres.csv | groupe, grade_computation, echelon_service_provisoire, echelon_base_traitement_initial | groupe |
| grades.csv | groupe, grade, niveau, ordre | groupe + grade |
| echelons.csv | groupe, grade, echelon, ordre, points_indiciaires | groupe + grade + echelon |
| avancements.csv | groupe, grade_origine, grade_destination, regle_id, mois_depuis_nomination, mois_depuis_avancement_precedent, type_formation, jours_formation_min | à préciser selon les conditions et alternatives |
| regimes.csv | Référentiel réservé aux versions/régimes | id |
| references_legales.csv | Sources juridiques | id |

### Sémantique
- Les deux échelons de référence sont distincts : traitement du service provisoire et base du calcul du traitement initial à la nomination définitive. Ils renvoient au grade de computation. Le classement effectif reste à calculer.
- Le niveau prend les valeurs GENERAL ou SUPERIEUR. L'ordre des grades est défini sur toute la carrière, non séparément par niveau.
- L'échelon est une désignation; son ordre est une position distincte dans le grade. Les allongements sont des lignes supplémentaires, les remplacements figurent directement dans la structure effective.
- Les avancements en grade sont propres au groupe et à la transition. Les premières conditions cumulatives A1 sont saisies en mois et en jours de formation; une cellule vide signifie qu'aucune condition de ce type n'est renseignée, pas nécessairement qu'elle est juridiquement inapplicable. Les types de formation sont distincts; la liste des paramètres sera adaptée aux autres groupes.
- L'avancement en échelon relève d'une règle commune du moteur, sans répétition des conditions dans les CSV.

### Validation prévue
Unicité des clés, intégrité des références, ordres positifs et uniques dans chaque séquence, niveaux cohérents, échelons de référence présents dans le grade de computation, valeurs indiciaires renseignées avant toute utilisation en production et transitions reliant des grades du même groupe. Comparer les grades homonymes entre groupes pour faciliter la détection d'écarts de saisie, sans interdire les différences légitimes.

Le jeu de données doit être associé à une version et une date de référence juridique (mécanisme à définir). Les dates de validité par ligne ne sont pas nécessaires pour la première version à régime unique, sous réserve de validation. Les fichiers regimes.csv et references_legales.csv sont conservés pour la traçabilité et les extensions.

## Statut
Les six identifiants de groupe sont renseignés. A1 : 5 grades, 51 échelons, 4 transitions et deux échelons de référence, transcrits du document A1.pdf (p. 95 et page suivante, sections B et C). Les cinq autres groupes restent à renseigner. Aucun moteur de calcul ni validation juridique indépendante à ce stade. Le PDF fourni n'est pas publié dans le dépôt.

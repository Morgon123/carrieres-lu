# Modèle de données

## Périmètre et principes (14 décembre 2026)

Fonctionnaires communaux relevant du régime actuel. Les six groupes de traitement communiqués sont A1, A2, B1, C1, C2 et C2bis. Chaque groupe comprend une succession de grades répartis en niveau général puis supérieur. Un même numéro de grade peut avoir une structure différente selon le groupe : allongements ou remplacement d'un échelon notamment.

La structure effective de chaque groupe sera saisie intégralement, sans héritage d'un grade standard ni application d'exceptions lors du calcul. La duplication limitée des échelons communs est volontaire. Le schéma ci-dessous est une proposition technique basée sur les indications métier; les valeurs indiciaires, grades et conditions ne sont pas encore validés.

## Fichiers
CSV UTF-8, séparateur point-virgule; dates ISO AAAA-MM-JJ si nécessaires. Une cellule vide n'implique pas zéro.

| Fichier | Colonnes | Clé |
|---|---|---|
| carrieres.csv | groupe, echelon_depart | groupe |
| grades.csv | groupe, grade, niveau, ordre | groupe + grade |
| echelons.csv | groupe, grade, echelon, ordre, points_indiciaires | groupe + grade + echelon |
| avancements.csv | groupe, grade_origine, grade_destination, regle_id | à préciser selon les conditions et alternatives |
| regimes.csv | Référentiel réservé aux versions/régimes | id |
| references_legales.csv | Sources juridiques | id |

### Sémantique
- L'échelon de départ se rapporte au premier grade du niveau général; son interaction avec la fixation du traitement initial reste à préciser.
- Le niveau prend les valeurs GENERAL ou SUPERIEUR. L'ordre des grades est défini sur toute la carrière, non séparément par niveau.
- L'échelon est une désignation; son ordre est une position distincte dans le grade. Les allongements sont des lignes supplémentaires, les remplacements figurent directement dans la structure effective.
- Les avancements en grade sont propres au groupe et à la transition. Les conditions précises seront modélisées après leur définition juridique.
- L'avancement en échelon relève d'une règle commune du moteur, sans répétition des conditions dans les CSV.

### Validation prévue
Unicité des clés, intégrité des références, ordres positifs et uniques dans chaque séquence, niveaux cohérents, échelon de départ présent dans le premier grade, valeurs indiciaires renseignées avant toute utilisation en production et transitions reliant des grades du même groupe. Comparer les grades homonymes entre groupes pour faciliter la détection d'écarts de saisie, sans interdire les différences légitimes.

Le jeu de données doit être associé à une version et une date de référence juridique (mécanisme à définir). Les dates de validité par ligne ne sont pas nécessaires pour la première version à régime unique, sous réserve de validation. Les fichiers regimes.csv et references_legales.csv sont conservés pour la traçabilité et les extensions.

## Statut
Les six identifiants de groupe sont renseignés. Les autres données sont encore vides. Aucun résultat statutaire ne peut être produit.

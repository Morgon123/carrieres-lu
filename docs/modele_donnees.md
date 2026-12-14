# Modèle de données

## Périmètre et principes (14 décembre 2026)
Fonctionnaires communaux sous le régime actuel. Six groupes de traitement : A1, A2, B1, C1, C2 et C2bis. L'utilisateur a précisé que les sous-groupes sont équivalents sauf C2bis, qui distingue agent de transport et agent municipal. Sept structures principales sont donc définies. Les cas particuliers au sein du sous-groupe transport et le classement initial municipal restent à préciser.

Chaque carrière est identifiée par carriere_id, distinct du groupe. Les grades et échelons sont définis intégralement par carrière, sans héritage ni exceptions appliquées à la grille pendant le calcul. Les grades sont des chaînes de caractères (7bis, 8bis notamment); l'ordre explicite détermine la progression.

## Fichiers
CSV UTF-8, séparateur point-virgule; dates ISO AAAA-MM-JJ si nécessaires.

| Fichier | Clé et objet |
|---|---|
| carrieres.csv | carriere_id; groupe, libellé, grade de computation, échelons de référence, statut des paramètres initiaux |
| grades.csv | carriere_id + grade; niveau et ordre |
| echelons.csv | carriere_id + grade + echelon; ordre et points indiciaires |
| avancements.csv | carriere_id + grade_origine + grade_destination; conditions |
| regimes.csv | id; réservé aux versions/régimes |
| references_legales.csv | id; sources juridiques |

### Paramètres d'avancement
- regle_id : AVANCEMENT_GENERAL ou PROMOTION_SUPERIEUR (fonctions communes à implémenter).
- mois_depuis_nomination : seuil depuis nomination définitive.
- mois_depuis_avancement_precedent : délai minimal depuis l'avancement ou la promotion précédente.
- type_formation et jours_formation_min : type et durée de formation (cycle de management public distinct de formation continue).
- examen_promotion_requis : premier examen; 1 = requis, 0 = non indiqué comme condition directe de cette transition.
- age_dispense_examen_dernier_avancement : âge de dispense pour un **dernier** avancement; ne pas en déduire un accès automatique aux grades suivants.
- deuxieme_examen_requis, rang_utile_requis : conditions d'accès au niveau supérieur du transport.
- Les conditions sont cumulatives sauf la dispense d'examen explicitement prévue. Une cellule vide n'est pas zéro; pour les paramètres d'avancement elle indique un seuil non renseigné dans la source. Pour les paramètres initiaux municipaux, elle indique une donnée non résolue.
- Les modalités de date d'effet, d'ancienneté, de formation et de classement restent à définir avant implémentation.

### Paramètres initiaux
Deux échelons distincts dans le grade de computation : traitement du service provisoire et base du calcul du traitement initial. Le statut TRANSCRIT n'est pas une validation légale. CAS_PARTICULIER_A_PRECISER et A_VERIFIER imposent de résoudre les cas concernés avant utilisation; ne pas appliquer un défaut silencieusement. Voir [points à clarifier](points_a_clarifier.md).

### Validation prévue
Unicité des clés et ordres, intégrité des références, niveaux cohérents, valeurs indiciaires renseignées, échelons de référence valides lorsqu'ils sont connus, transitions adjacentes au sein de la même carrière. Comparer les grades homonymes sans interdire les différences légitimes.

Le jeu de données doit être associé à une version et date de référence juridique (mécanisme à définir). Pas de dates de validité par ligne pour le moment.

## Statut
7 carrières, 39 associations carrière-grade, 442 lignes d'échelons, 32 transitions transcrites des documents A1.pdf (p. 95 et suivante) et CARR.pdf (p. 101–112, pagination imprimée déduite des pages impaires). Aucune validation indépendante de la législation ni moteur de calcul. Les PDF fournis ne sont pas publiés dans le dépôt.

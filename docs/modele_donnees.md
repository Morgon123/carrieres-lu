# Modèle de données

## Périmètre et principes (14 décembre 2026)
Fonctionnaires communaux sous le régime actuel. Six groupes de traitement : A1, A2, B1, C1, C2 et C2bis. L'utilisateur a précisé que les sous-groupes partagent leur grille et leur progression sauf C2bis, qui distingue agent de transport et agent municipal. Le sous-groupe A1 Enseignement partage les grilles et les seuils d’ancienneté A1, avec formation continue à la place du cycle de management public et uniquement des avancements en traitement. Le moteur adapte les deux transitions supérieures à un délai minimal de 12 mois (au lieu de 36). Sept structures principales sont donc définies. Tous les sous-groupes recensés dans les extraits fournis sont néanmoins sélectionnables dans le formulaire, via un référentiel séparé reliant chaque sous-groupe à sa carrière de calcul. Les paramètres initiaux des deux carrières C2bis ont été confirmés par l'utilisateur : grade 3, échelon 4 pour le service provisoire et échelon 3 comme base du traitement initial. La substitution du grade 4 pour certains agents de transport est exclue car elle n'existe plus en pratique selon l'utilisateur.

Les employés communaux disposent de cinq carrières distinctes (E_A1, E_A2, E_B1, E_C1, E_C2), avec sous-groupes préfixés E_. Voir [employés communaux](employes_communaux.md). Chaque carrière est identifiée par carriere_id, distinct du groupe. Les grades et échelons sont définis intégralement par carrière, sans héritage ni exceptions appliquées à la grille pendant le calcul. Les grades sont des chaînes de caractères (7bis, 8bis notamment); l'ordre explicite détermine la progression.

## Fichiers
CSV UTF-8, séparateur point-virgule; dates ISO AAAA-MM-JJ si nécessaires.

| Fichier | Clé et objet |
|---|---|
| carrieres.csv | carriere_id; groupe, libellé, grade de computation, échelons de référence, statut des paramètres initiaux |
| sous_groupes.csv | sous_groupe_id; groupe, libellé et carriere_id correspondant (31 options) |
| grades.csv | carriere_id + grade; niveau et ordre |
| echelons.csv | carriere_id + grade + echelon; ordre et points indiciaires |
| avancements.csv | carriere_id + grade_origine + grade_destination; conditions |
| regimes.csv | id; réservé aux versions/régimes |
| references_legales.csv | id; sources juridiques |

### Paramètres d'avancement
- regle_id : AVANCEMENT_GENERAL ou PROMOTION_SUPERIEUR (fonctions communes à implémenter).
- mois_depuis_nomination : seuil depuis nomination définitive ou début de carrière.
- mois_depuis_avancement_precedent : délai minimal depuis l'avancement ou la promotion précédente.
- type_formation et jours_formation_min : type et durée de formation (cycle de management public distinct de formation continue).
- examen_promotion_requis : premier examen; 1 = requis, 0 = non indiqué comme condition directe de cette transition. B1 9 → 10 explicitement requis (confirmation utilisateur). En outre, une dispense utilisée ne vaut pas réussite pour les transitions ultérieures; appliquer la règle commune décrite dans examen_promotion.md.
- age_dispense_examen_dernier_avancement : âge de dispense pour un **dernier** avancement sans examen; effet au premier jour du mois qui suit le mois du 50e anniversaire. L'examen reste requis pour la poursuite ultérieure de la carrière.
- deuxieme_examen_requis, rang_utile_requis : conditions d'accès au niveau supérieur du transport.
- Les conditions sont cumulatives sauf la dispense d'examen explicitement prévue. Une cellule vide n'est pas zéro; pour les paramètres d'avancement elle indique un seuil non renseigné dans la source.
- Les modalités de date d'effet, d'ancienneté, de formation et de classement restent à définir avant implémentation.

### Paramètres initiaux
Deux échelons distincts dans le grade de computation : traitement du service provisoire et base du calcul du traitement initial. Les statuts TRANSCRIT et CONFIRME_UTILISATEUR distinguent les données transcrites des corrections confirmées par l'utilisateur; aucun ne constitue une validation légale indépendante. Voir [points à clarifier](points_a_clarifier.md).

### Validation prévue
Unicité des clés et ordres, intégrité des références (dont la correspondance groupe/sous-groupe/carrière), niveaux cohérents, valeurs indiciaires renseignées, échelons de référence valides lorsqu'ils sont connus, transitions adjacentes au sein de la même carrière. Comparer les grades homonymes sans interdire les différences légitimes.

Le jeu de données doit être associé à une version et date de référence juridique (mécanisme à définir). Pas de dates de validité par ligne pour le moment.

## Statut
Pour les employés : 5 carrières, 22 grades, 239 échelons, 17 transitions d'après CARREC.pdf. Totaux : 12 carrières, 61 grades, 681 échelons, 49 transitions.

Pour les fonctionnaires : 7 carrières, 39 associations carrière-grade, 442 lignes d'échelons, 32 transitions transcrites des documents A1.pdf (p. 95 et suivante) et CARR.pdf (p. 101–112, pagination imprimée déduite des pages impaires). Les paramètres initiaux sont renseignés pour les sept carrières. Moteur de calcul initial implémenté et testé; aucune validation indépendante de la législation. Les PDF fournis ne sont pas publiés dans le dépôt.

Les correspondances de `regles_references.csv` peuvent aussi utiliser un identifiant de sous-groupe (actuellement `A1_ENSEIGNEMENT`) pour sélectionner une base juridique spécifique sans dupliquer la carrière de calcul. Pour ce sous-groupe, les références du RGD traitements et de la circulaire 3757 sont remplacées par celles de la loi du 26.07.2023 ; les références communes du statut général pertinentes restent applicables.

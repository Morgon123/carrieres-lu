# Modèle de données

Proposition initiale. Les CSV contiennent uniquement des en-têtes; aucune valeur statutaire n'a été validée.

Encodage UTF-8, séparateur point-virgule, dates ISO AAAA-MM-JJ. Identifiants stables, références explicites et périodes de validité à préciser. Une cellule vide n'implique pas une valeur zéro.

| Fichier | Objet |
|---|---|
| carrieres.csv | Régime, catégorie, groupe, sous-groupe |
| grades.csv | Grades associés aux carrières et niveaux |
| echelons.csv | Échelons et points indiciaires |
| avancements.csv | Transitions autorisées et référence de règle |
| regimes.csv | Régimes statutaires |
| references_legales.csv | Sources juridiques |

Les identifiants des grades doivent distinguer les versions historiques lorsque nécessaire. Les conditions complexes seront implémentées dans le moteur, et non sous forme de code exécutable dans les CSV.

À valider : terminologie, cardinalités, grades partagés, échelons spéciaux, périodes de validité et représentation des conditions cumulatives.

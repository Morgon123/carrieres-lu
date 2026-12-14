# Architecture et feuille de route

Statut : proposition initiale à valider.

## Modules
1. data/ : référentiels statutaires versionnés.
2. app/engine/ : calcul chronologique, ancienneté, traitement initial, avancements et promotions.
3. app/rules/ : règles propres aux régimes et périodes.
4. app/templates/ : formulaire et présentation des résultats.
5. app/export/ : export Excel.
6. tests/ : tests unitaires, intégration et cas pratiques.

## Étapes
- [x] Initialisation documentaire
- [ ] Validation du modèle de données et saisie d'une première carrière
- [ ] Formalisation des règles légales et cas limites
- [ ] Moteur de calcul
- [ ] Validation par cas pratiques
- [ ] Formulaire web dynamique
- [ ] Affichage et export Excel
- [ ] Déploiement Docker

## Résultats
Chaque événement doit indiquer sa date, sa nature, la situation avant/après, les points indiciaires, la règle appliquée, sa base légale et le statut (constaté, calculé, conditionnel, projeté). L'export doit permettre de retracer les paramètres et versions des règles.

## Confidentialité
Pas de données nominatives dans GitHub, les tests, les journaux ou la télémétrie. Pas de persistance des dossiers par défaut.

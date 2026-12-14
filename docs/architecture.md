# Architecture et feuille de route

Statut : architecture proposée; périmètre initial validé le 14 décembre 2026.

## Périmètre validé
- Fonctionnaires et employés communaux, sous les régimes actuels.
- Pas de reconstitution de situations relevant d'anciens régimes, ni de prise en charge des fonctionnaires de l'État, du groupe D1 des employés ou des droits transitoires.
- Simulation jusqu'au dernier échelon du dernier grade accessible, sans limite d'âge; aucune interruption de carrière en V1. Durée normale du service provisoire au choix (24 ou 36 mois), initiation des employés de 24 mois. Le supplément personnel à 55 ans est implémenté; voir supplement_55_ans.md.
- Les règles, les données et leur version juridique restent séparées afin de permettre les mises à jour ultérieures.
- La date de référence, les textes applicables, les cas particuliers et les modalités exactes de calcul restent à valider.

## Modules
1. data/ : référentiels statutaires versionnés.
2. app/engine/ : calcul chronologique, ancienneté, traitement initial, avancements et promotions.
3. app/rules/ : règles propres aux régimes et périodes.
4. app/templates/ : formulaire et présentation des résultats.
5. app/export_excel.py et app/export_pdf.py : exports Excel et PDF.
6. tests/ : tests unitaires, intégration et cas pratiques.

## Étapes
- [x] Initialisation documentaire
- [x] Saisie des douze grilles de carrière (sept fonctionnaires, cinq employés) et des paramètres initiaux (validation juridique indépendante non effectuée)
- [ ] Formalisation des règles légales et cas limites
- [x] Première implémentation du moteur de calcul (13 tests automatisés réussis)
- [x] Validation de trois cas pratiques B1 (hors accessoires); autres carrières à valider indépendamment
- [x] Formulaire web dynamique (FastAPI, Jinja2, JavaScript natif)
- [x] Affichage des résultats et impression PDF (A4 en couleurs, conditions sur une page séparée)
- [x] Supplément personnel à 55 ans (périmètre V1; règles propres à chaque statut, référence réglementaire employés à confirmer)
- [x] Extension employés communaux : [règles spécifiques](employes_communaux.md)
- [x] Export Excel (fiche A4 et feuille Conditions)
- [ ] Déploiement Docker

## Saisie
Prototype web disponible via app.main:app. Validation serveur indépendante des contrôles client; aucun stockage des dossiers. Les tests HTTP passent; la validation visuelle dans un navigateur et les tests interactifs restent à réaliser. Voir README pour le lancement local. Ne pas exposer le prototype sans authentification ni TLS.
Voir [formulaire individuel](formulaire.md) pour les champs confirmés et les hypothèses de projection.

## Résultats
Chaque événement doit indiquer sa date, sa nature, la situation avant/après, les points indiciaires, la règle appliquée, sa base légale et le statut (constaté, calculé, conditionnel, projeté). Les événements simultanés sont conservés sur des lignes distinctes, à date identique, avec un ordre stable et le classement après chaque événement : nomination définitive puis échelon, ou ordre le plus favorable pour changement de grade et échelon. La fiche présente la computation fictive et le développement de la carrière dans un seul tableau (Date, Gr./Éch., Échéance, Points, Primes, Remarques), sans ligne de nomination provisoire. Date est réservée au début fictif, à la nomination définitive, aux avancements en grade et promotions, ainsi qu'aux événements propres au supplément à 55 ans; Échéance est réservée aux avancements en échelon, fictifs ou non. La colonne Remarques contient « Max. » pour tout classement au dernier échelon du grade effectif, allongements compris, sans supprimer les remarques existantes. Les deux séries restent distinctes dans le moteur. L'export reprend cette présentation, les dates originales et retenues, les conditions et hypothèses; le classeur contient les résultats calculés et non des formules indépendantes.

## Confidentialité
Pas de données nominatives dans GitHub, les tests, les journaux ou la télémétrie. Pas de persistance des dossiers par défaut.

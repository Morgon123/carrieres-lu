# Carrières LU — recette de la version candidate 0.2.4-rc1

## Périmètre

Version candidate Windows x64 destinée aux tests de données fictives. Pas de publication GitHub Release, ni de validation administrative. Le coffre et son format de sauvegarde restent compatibles avec les versions 0.2.0 à 0.2.3 ; les anciennes bases non chiffrées ne sont pas migrées. Le périmètre fonctionnel est gelé.

Code du candidat : [2486b1a3b127879e7113b0d50ef3e8f08afddde6](https://github.com/Morgon123/carrieres-lu/commit/2486b1a3b127879e7113b0d50ef3e8f08afddde6).

## Recette automatique

[Exécution Windows x64](https://github.com/Morgon123/carrieres-lu/actions/runs/51351683200). Le candidat a passé le contrôle indépendant du moteur et le contrôle de dépendances. La compilation et la recette Windows complète sont en cours lors de la rédaction ; consulter l'exécution pour l'état et les artefacts vérifiés. Ne pas considérer le candidat comme validé avant la fin réussie de cette recette.

Le contrôle RustSec du candidat a réussi pour 600 dépendances, avec sept avertissements de fin de maintenance autorisés (bincode, chrono, pin-utils, ttf-parser, zbus_names, zvariant, zvariant_derive), identiques à ceux de la recette 0.2.3. Ce contrôle n'est pas une garantie d'absence de vulnérabilité. Ces avertissements, notamment la dépendance directe chrono, restent à suivre avant diffusion publique.

## Recette manuelle sur un poste Windows de test

Utiliser un compte Windows de test séparé (ou une machine virtuelle) et uniquement des dossiers fictifs. L'extraction du nouvel exécutable dans un autre dossier ne sépare pas les coffres du même compte Windows.

### Installation et calcul

- [ ] Extraire le ZIP, vérifier la somme SHA-256, lancer l'exécutable ; le titre indique `0.2.4-rc1`. Le candidat n'est pas signé.
- [ ] Parcourir les onglets, les menus, les dialogues modaux, les champs de date et les messages de validation ; contrôler l'affichage à 100 % et à un facteur d'échelle supérieur.
- [ ] Tester le cas B1 (né le 01.09.1998, entrée le 01.09.2026, 24 mois de service provisoire, aucune réduction, bonification du 01.09.2016 au 01.09.2026). Au 01.09.2031 : avancement en grade 8/9 = 275, puis échelon 8/10 = 287.
- [ ] Tester le cas transport (né le 01.09.2000, entrée le 01.09.2026, 24 mois de service provisoire, aucune réduction, bonification du 01.09.2018 au 01.09.2026, deuxième examen 01.09.2040). Au 01.09.2043 : échelon 7bis/12 = 310, puis promotion 8/14 = 332.
- [ ] Vérifier que la fin d'une période de bonification égale à la date d'entrée est acceptée et qu'une fin postérieure est refusée.

### Dossiers et PDF

- [ ] Créer deux personnes fictives, enregistrer leurs carrières, créer et remplacer des révisions, annuler un dialogue, changer de personne/révision, supprimer une révision, vérifier la recherche partielle et le chargement de la dernière révision.
- [ ] Fermer puis relancer l'application ; retrouver les dossiers et révisions enregistrés.
- [ ] Exporter un PDF, vérifier les pages de conditions et bases légales, ouvrir puis fermer le lecteur PDF ; remplacer le même fichier. En cas de refus d'écriture, vérifier que le fichier précédent reste intact.
- [ ] Vérifier que le matricule n'apparaît ni dans le PDF ni dans le nom proposé.

### Coffre et récupération (sur données fictives)

- [ ] Créer le coffre, conserver séparément la clé de récupération, contrôler verrouillage manuel et automatique, déverrouillage, modification du mot de passe.
- [ ] Lancer un export puis laisser le coffre se verrouiller ; la réponse tardive ne produit pas d'export. Vérifier également Windows + L, veille/reprise et les dialogues de fichiers.
- [ ] Créer une sauvegarde .clubak et vérifier sa restauration sur un poste ou compte de test différent avec le mot de passe **en vigueur au moment de la sauvegarde**.
- [ ] Vérifier personnes, révisions et PDF après restauration ; répéter avec la clé de récupération.
- [ ] Vérifier qu'un mot de passe erroné et une sauvegarde volontairement tronquée sont refusés sans remplacement du coffre existant.

### Avant bêta publique

- [ ] Recette manuelle ci-dessus, notamment sauvegarde/restauration, validée et datée.
- [ ] Réserves documentaires Q02–Q04 du registre examinées.
- [ ] Vérification des conditions de licence et des obligations de redistribution des dépendances, décision quant à la signature de l'exécutable et modalités de distribution.
- [ ] Notice, limites du calcul et règles de protection des données vérifiées ; finaliser les modalités de retour d'erreur avec données fictives.

Une recette automatique réussie n'autorise pas l'usage de données réelles ou la diffusion publique à elle seule.

# Modèle logique SQLite — Carrières LU Desktop

Spécification de conception v1, 16.12.2026. Ce document est un contrat pour les futures migrations SQLite, pas un schéma déployé. Voir [architecture](architecture_desktop.md). Les noms SQL sont indicatifs. Toute migration devra être testée avant activation.

## 1. Conventions

- Identifiants UUID (texte) pour les objets stables et les révisions partageables, jamais un code de grade comme clé globale. Un identifiant de groupe/grade reste identique entre snapshots si l'identité juridique est conservée ; une réforme avec nouvelle identité crée un nouvel identifiant.
- Dates civiles ISO AAAA-MM-JJ, horodatages techniques UTC distincts. Fin exclue pour les plages ; NULL signifie sans terme renseigné. Les dates de périodes professionnelles conservent la sémantique du moteur (ne pas les convertir implicitement en dates de calendrier).
- Unité explicite : mois, jours, années, points indiciaires entiers selon les règles actuelles. Pas de nombres flottants pour les droits calculés.
- Les objets métiers sont validés à la lecture et à l'écriture ; les références composites empêchent de rattacher une ligne à un grade d'un autre snapshot. Les clés étrangères sont activées sur toute connexion. Les révisions figées ne sont pas modifiables par le service ; des triggers protègent en plus les écritures accidentelles.
- JSON canonique versionné uniquement pour les paramètres typés, traces, données d'entrée extensibles et modèles de fiche. Validation par schéma et limites de taille ; jamais de pickle, code, expressions SQL ou évaluateur arbitraire.
- Tous les champs requis, CHECK, contraintes d'unicité et index seront définis dans les migrations effectives. Les opérations de validation et de gel, changements de calendrier et enregistrement de révision sont transactionnelles.

## 2. Catalogue réglementaire

Chaque snapshot est complet. Les identifiants techniques des objets sont stables à travers les snapshots, mais toute valeur est propre au snapshot. Dans le tableau ci-dessous V = catalogue_version_id.

| Table | Clé principale / contenu |
|---|---|
| catalogue_version | id, parent_id, libelle, date_reference, etat (BROUILLON/FIGE), cree_utc, fige_utc, format_version, moteur_compatible, hash_contenu, origine, note_validation |
| statut | (V, statut_id), code, libelle, ordre |
| groupe | (V, groupe_id), statut_id, code, libelle, ordre |
| carriere | (V, carriere_id), groupe_id, code, libelle |
| sous_groupe | (V, sous_groupe_id), groupe_id, carriere_id, code, libelle, ordre |
| grade | (V, carriere_id, grade_id), code, libelle, niveau, ordre |
| echelon | (V, carriere_id, grade_id, echelon_id), numero, ordre, points_indiciaires |
| regle | (V, regle_id), type, politique_id, schema_version, priorite, parametres_json, libelle |
| regle_portee | (V, regle_id, portee_id), statut/groupe/carriere/sous_groupe/grade selon type, règle de sélection explicite |
| regle_avancement | (V, regle_id), carriere_id, grade_origine_id, grade_destination_id, nature, délais, conditions typées via regle |
| reference_legale | (V, reference_id), identifiant ELI ou autre source, intitulé, article, URL, publication, effet début/fin si connus, note |
| regle_reference | (V, regle_id, reference_id), statut_interpretation, note |
| validation_catalogue | id, V, date_utc, type (TECHNIQUE/METIER), statut, commentaire, jeu_de_tests, hash_contenu |

Les relations carriere/groupe/sous_groupe doivent être cohérentes dans le même V. Les contraintes incluent unicité des codes dans leur portée, ordres des grades et échelons, rattachement des règles et références, destinations dans la même carrière pour les transitions ordinaires. La validation métier vérifie en outre les types d'avancement, cas de dispense, exceptions et politiques de passage. Un paramètre non interprété par le moteur empêche la validation pour calcul automatique. Les validations portent sur le hash exact, non sur un libellé de version.

### Correspondance des sources 0.2

| Source actuelle | Destination prévue |
|---|---|
| carrieres.csv | statut, groupe, carriere et règles de classement initial |
| sous_groupes.csv | sous_groupe |
| grades.csv | grade |
| echelons.csv | echelon |
| avancements.csv | regle, regle_avancement, regle_portee |
| references_legales.csv | reference_legale |
| regles_references.csv | regle_reference |
| règles Python actuellement codées en dur | politiques typées, paramètres extraits progressivement, identifiants d'implémentation et tests |

Les lignes initiales sont importées en conservant les identifiants du référentiel existant comme codes externes. Le premier snapshot est celui du 01.08.2026 en mode fixe. L'import vérifie les fichiers, les clés, la correspondance des règles et la parité des résultats ; les champs dont la période d'effet est inconnue restent inconnus. Le statut des employés ne sera plus déterminé seulement par le préfixe E_ après migration, mais l'adaptateur doit préserver ce comportement jusqu'à la parité.

## 3. Calendrier réglementaire

| Table | Clé principale / contenu |
|---|---|
| calendrier | id, libelle, description, edition_active_id (pointeur de travail) |
| calendrier_edition | id, calendrier_id, parent_id, etat BROUILLON/FIGE, date_utc, format_version, hash_contenu |
| calendrier_plage | (edition_id, plage_id), date_debut_incluse, date_fin_exclue NULL, catalogue_version_id, nature (DROIT_DOCUMENTE/SCENARIO), note, source |
| reforme | (edition_id, reforme_id), plage_avant_id, plage_apres_id, date_effet, libelle, source, priorité_evenements |
| reforme_regle | (edition_id, reforme_id, regle_id), portée explicite, conditions de cohorte, politique de passage versionnée, paramètres typés, références avant/après |

Le calendrier ne référence que des snapshots figés lors de son gel. Une édition peut contenir des lacunes documentées ; elle ne permet pas de calculer en traversant une lacune. Un contrôle d'intersection doit exister au niveau service et SQLite pour INSERT/UPDATE :

    debut_A < fin_B (ou fin_B IS NULL)
    ET debut_B < fin_A (ou fin_A IS NULL)

Deux plages contiguës sont valides. Une plage sans terme ne peut être suivie d'une autre dans la même édition sans la scinder en brouillon. Une réforme relie deux plages contiguës de la même édition à leur date de jonction. Une règle de passage doit expliquer chaque situation pertinente ou indiquer explicitement qu'elle n'est pas prise en charge. La résolution renvoie exactement une plage, ou une erreur de couverture/ambiguïté. Ne jamais utiliser un fallback historique silencieux. L'édition active est un choix de travail mutable ; les révisions individuelles ne pointent jamais vers ce pointeur mais vers un identifiant figé.

## 4. Données individuelles et révisions

| Table | Clé principale / contenu |
|---|---|
| dossier | id, libelle_local, cree_utc, modifie_utc, etat (actif/archivé si souhaité) |
| scenario | id, dossier_id, libelle, revision_active_id, cree_utc |
| revision | id, scenario_id, parent_revision_id, revision_auto_origine_id, etat BROUILLON/FIGEE, nature AUTO/MANUEL/REPRISE, date_utc, moteur_version, format_snapshot, mode FIXE/HISTORIQUE/PROJECTION, catalogue_fixe_id ou calendrier_edition_id, date_reference_calcul, horizon, hypothese_projection, motif, hash_snapshot |
| parametres_revision | revision_id, nom/prénom facultatifs, naissance, statut/groupe/sous_groupe de départ, recrutement, durée/réduction, examens et formations, autres données d'entrée typées, politique de départ/reprise |
| periode_revision | (revision_id, periode_id), ordre_saisie, employeur facultatif, dates saisies |
| etat_reprise | revision_id, date, classement et historique minimal des droits et échéances (schéma typé), justification, source |
| resultat_auto | revision_id, données canoniques et version de format du résultat automatique, hypothèses, trace du moteur (pour calcul/reprise) |
| ligne_carriere | (revision_id, ligne_id), date_effet, ordre_jour, section (COMPUTATION/CARRIERE), nature, statut/groupe/sous_groupe, carriere_id, grade_id et code affiché, echelon_id et numéro affiché, points, primes, remarque, origine AUTO/MANUEL_AJOUT/MANUEL_MODIF/REPRISE_AUTO, catalogue_version_id si applicable, justification, ligne_source_revision_id et ligne_source_id |
| ligne_regle | (revision_id, ligne_id, trace_id), V, regle_id, reforme_regle si applicable, faits et motif structurés |
| modification | id, revision_id, ligne_id, action AJOUT/MODIFICATION/SUPPRESSION, avant_json, apres_json, justification |
| fiche_snapshot | revision_id, format_version, contenu_canonique_json, hash_contenu ; identité, paramètres, périodes retenues, totaux, lignes, hypothèses, fin, bases légales et contexte figés |
| parametre_application | cle, valeur typée, format_version ; aucune donnée de dossier nécessaire |

Le scénario appartient à un dossier. Les parents, révision automatique d'origine et lignes sources doivent appartenir au même dossier (et à la même branche de scénario lorsque requis). Une révision figée conserve son entrée et son résultat indépendamment des changements des paramètres de travail. Contraintes : catalogue fixe XOR édition de calendrier selon mode, versions figées seulement lors de l'enregistrement définitif, ordre unique par date/section, même identifiant de ligne dans des révisions dérivées, limites de taille, références cohérentes avec la version effective. Les valeurs d'une ligne manuelle hors grille peuvent être conservées comme libellés historiques libres, sans inventer une référence à un grade réglementaire inexistant ; signaler explicitement l'absence de correspondance. Les primes extensibles pourront utiliser une table ligne_accessoire si plusieurs accessoires sont introduits.

Le résultat canonique de la révision est construit à partir des entrées, lignes, hypothèses et références de cette révision. FicheSnapshot est un artefact figé et contrôlé à l'enregistrement, pas une deuxième source modifiable : la création/édition d'un brouillon régénère sa fiche avant validation, l'enregistrement écrit le tout dans une transaction. Vérifier le hash et la version de format à l'ouverture. Les exports lisent la fiche validée, sans appel au moteur. La comparaison distingue les lignes ajoutées, supprimées et modifiées ; le journal de modifications n'est pas inviolable.

## 5. Cycle des écritures

1. Créer un dossier en mémoire. Calculer à partir des entrées et du contexte choisi. Ne persister qu'après action Enregistrer.
2. En transaction, insérer dossier/scénario si nécessaire, révision et données d'entrée, périodes, résultat, lignes, traces et FicheSnapshot. Valider toutes les références et le contenu avant de figer.
3. Réouverture : lire la révision sélectionnée et vérifier les formats/intégrité. Aucun recalcul au chargement.
4. Modification : créer un brouillon de travail dérivé ; après validation sauvegarder une nouvelle révision avec parent. Une suppression de ligne dans le brouillon n'affecte pas les versions précédentes.
5. Recalcul : créer une nouvelle révision automatique ; choisir explicitement ancien/nouveau référentiel, et ne jamais réappliquer des modifications manuelles silencieusement.
6. Mise à jour du catalogue : cloner un snapshot, modifier/valider/figer ; nouvelle édition du calendrier en cas de changement d'affectation ou de réforme. Les anciennes références restent intactes.
7. Suppression du dossier sur confirmation : supprimer ses scénarios, révisions et données liées en transaction, sans supprimer les référentiels partagés. Gérer séparément sauvegardes et exports. Refuser la suppression d'un snapshot figé encore référencé ; autoriser le nettoyage contrôlé des brouillons ou paquets inutilisés.

## 6. Paquets et migrations

Un paquet de catalogue contient un manifeste (format, identifiants, hash, version minimale de moteur), snapshots, éditions de calendrier, règles de passage et références nécessaires. Aucun dossier, nom, période individuelle, paramètre de simulation ou historique. Validation complète avant import transactionnel ; même ID et même hash = déjà présent, même ID et hash différent = conflit à résoudre, jamais écrasement. Limiter tailles/quantités, interdire chemins hors paquet et données exécutables. Aucun appel réseau pendant import et validation.

Une migration locale est numérotée, exécutée transactionnellement après sauvegarde cohérente. Refuser l'ouverture en écriture d'une base créée par un format plus récent non pris en charge. Tester les contraintes, les restaurations, la conservation des anciens snapshots et les conversions de formats de fiche. En cas d'échec, la base d'origine reste intacte ; proposer récupération en lecture seule lorsque possible. Les index couvrent dossier/scénario, révisions, calendrier par édition/date et références de catalogue. Les champs personnels ne sont jamais exportés dans un paquet de règles.

## 7. Cas de test de conception (fictifs)

- Référentiel fixe R3 : résultats strictement identiques à 0.2 sur les cas de référence, dates d'entrée anciennes ou futures incluses.
- Édition C1 : R1 [2018-01-01, 2022-01-01), R2 [2022-01-01, 2026-08-01), R3 [2026-08-01, NULL). Le 2022-01-01 choisit R2 ; le 2026-08-01 choisit R3. Le 2017-12-31 n'a aucune couverture.
- Une correction de R2 produit R2bis et C2, avec les mêmes dates d'effet. Une révision enregistrée avec C1 conserve R2 et ses lignes ; recalcul sur C2 produit une nouvelle révision.
- Nouvelle réforme au 2028-01-01 : scinder R3 dans C3. Agent déjà au plafond : vérifier si une règle de passage lui permet une nouvelle progression. Sans règle couvrant sa situation, arrêt explicite.
- Réforme le jour d'un avancement : vérifier priorité et ordre des deux événements selon la politique documentée. Ne pas traiter deux fois la même échéance.
- Modification manuelle d'une ligne, ajout et suppression : PDF et Excel reflètent exactement la nouvelle fiche ; l'original et les bases légales de l'original restent identiques après un changement de référentiel.
- Export de catalogue : aucun nom, date de naissance, période d'emploi ou identifiant de dossier. Échec d'import/migration : aucune modification partielle.

Ces scénarios sont des tests techniques ; ils ne décrivent aucune réforme réelle du Luxembourg. Les tables et invariants ne sont pas encore implémentés.

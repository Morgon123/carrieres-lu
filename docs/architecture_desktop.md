# Architecture cible — Carrières LU Desktop

Décision de conception du 16.12.2026. Base commune : release/0.2, commit a6065b2 ; prototype natif : experiment/desktop-qt. Ce document prépare la réalisation ; aucune nouvelle fonctionnalité de persistance ou de calcul historique n'est activée par ce plan.

## 1. Objectif et périmètre

Faire évoluer le prototype Qt Widgets en application de gestion locale de dossiers et en simulateur de carrières à référentiel statutaire éditable et daté. Permettre :

- sauvegarde, recherche, réouverture et suppression des dossiers ;
- conservation du calcul initial, scénarios, versions successives et édition des lignes (ajout, modification, suppression) ;
- modification des paramètres individuels, recalcul explicite, comparaison et, ultérieurement, reprise à partir d'une situation administrative établie ;
- édition des statuts, groupes, sous-groupes, structures de carrière, grades, échelons, points indiciaires et conditions d'avancement ;
- calendrier des versions du référentiel, règles de passage lors des réformes, calcul historique et projection documentée ;
- exports PDF/XLSX de la version sélectionnée, sans recalcul implicite.

Architecture strictement locale par défaut : aucun serveur HTTP, compte cloud, télémétrie, synchronisation ou mise à jour automatique. Les branches web et les releases 0.1/0.2 restent inchangées.

## 2. Séparation des responsabilités

    Qt Widgets
      Dossiers | Éditeur de carrière | Référentiel | Calendrier | Comparaison
                         |
                  Services applicatifs
         DossierService / RevisionService / CatalogueService
         CalendrierService / SimulationService / ExportService
                         |
              Domaine indépendant de Qt et SQLite
       Données individuelles + Référentiel + Politique temporelle
       Moteur statutaire / Moteur de réformes / Trace des décisions
       FicheSnapshot (modèle de présentation figé)
                         |
             Interfaces de dépôt (repositories)
                         |
               SQLite local + migrations
                         |
       Exports explicites PDF/XLSX et catalogue sans données personnelles

Le moteur reste une fonction déterministe, sans accès direct à une base ou à l'interface : il reçoit un dossier, un contexte de règles immuable et des options explicites. Le service charge ces données depuis SQLite ; les widgets ne contiennent ni SQL ni calcul statutaire. Les échanges se font au moyen d'objets typés et validés, et non de chaînes SQL ou Python construites par l'utilisateur.

### Modules proposés (noms indicatifs)

| Module | Responsabilité |
|---|---|
| app/engine/ | Moteur actuel, objets du domaine et futur calcul temporel ; aucun import Qt ou SQLite |
| app/referentiel/ | Modèle du catalogue, construction/validation de snapshots, résolveur de calendrier, règles typées |
| app/application/ | Contrats des services, construction et validation du dossier, calcul et modèle de fiche commun |
| app/export/ | Rendu PDF/XLSX d'une fiche figée ; adaptateurs de compatibilité pour les exports actuels |
| desktop/ui/ | Fenêtres, modèles Qt QAbstractTableModel, dialogues et actions annuler/rétablir |
| desktop/persistence/ | SQLite, transactions, migrations, sauvegardes, dépôts |
| desktop/services/ | Orchestration locale des éditions, révisions et exports |
| tests/ | Tests existants du moteur et du web ; tests dédiés référentiel, calendrier, stockage et desktop |

Les noms de fichiers actuels ne seront déplacés qu'après introduction de tests de compatibilité. Extraire les libellés, conditions, validation et construction du dossier actuellement dupliqués entre main.py et desktop/service.py. Conserver l'API calculer(dossier, referentiel) pour le mode 0.2 ; introduire ensuite une API distincte pour le calcul temporel. Les exports actuels app/export_pdf.py et app/export_excel.py appellent encore supplement_55 et bases_legales : ils devront être adaptés à un modèle de fiche figé avant activation de l'éditeur de carrière.

## 3. Base SQLite et indépendance des dossiers

Une base SQLite locale par espace de travail, avec deux ensembles de tables strictement séparés : données individuelles et catalogue réglementaire. Les versions du catalogue nécessaires aux anciens résultats sont conservées dans la même base afin qu'un dossier reste reproductible sans dépendre d'un fichier externe. Les catalogues et calendriers peuvent être exportés/importés séparément sous forme de paquet non exécutable, sans aucune donnée individuelle, pour partager des référentiels entre postes. Un paquet importé ne modifie jamais silencieusement les versions existantes.

Choix proposé : une base par utilisateur/espace de travail sur disque local, mono-utilisateur dans un premier temps. Pas de base SQLite ouverte simultanément sur un partage réseau, ni synchronisation brute de la base ouverte. Aucun dossier enregistré automatiquement ; l'utilisateur choisit d'enregistrer un dossier et son calcul. Le modèle autorise un catalogue commun importable, pas une base RH centralisée. La multi-utilisation simultanée et les droits par agent sont un projet séparé.

Le [modèle logique](modele_donnees_desktop.md) précise les tables, les identifiants, les états, les contraintes et la conservation des références.

## 4. Deux axes de versionnement indépendants

### Versions des dossiers et des calculs

Un dossier possède plusieurs scénarios ; chaque scénario possède un arbre de révisions. Une révision conserve la copie exacte des données d'entrée, des périodes, du contexte réglementaire, des résultats automatiques, des lignes affichées, des hypothèses et des références légales. Le calcul original est figé. L'édition manuelle crée un brouillon dérivé, puis une nouvelle révision lors de l'enregistrement. Les identifiants de lignes restent stables pour comparer les ajouts, modifications et suppressions ; les lignes nouvelles portent un identifiant nouveau.

Une révision enregistrée ne change pas lorsque le référentiel est mis à jour. L'ouverture restitue les données sauvegardées ; le recalcul est toujours une action explicite qui crée une nouvelle révision. La suppression d'un dossier est une véritable suppression des données associées, pas un archivage permanent imposé.

### Versions du référentiel

Une version est un instantané complet et cohérent : statuts, groupes, sous-groupes, carrières, grades, grilles, conditions, exceptions, paramètres de calcul, accessoires et références. Pour une modification isolée, dupliquer le dernier instantané en brouillon, modifier la partie concernée, valider et figer. Les valeurs inchangées sont héritées par copie ; aucune cascade temporelle implicite de champs isolés. Les identifiants techniques stables permettent de comparer deux versions ; les codes/libellés visibles peuvent évoluer. Les objets supprimés ne disparaissent que dans les versions nouvelles.

Les versions figées sont immuables par les services applicatifs. Une correction de transcription crée une version nouvelle, même lorsque sa date d'effet est identique. Un hash SHA-256 du contenu canonique et le numéro de format permettent d'identifier le contenu exact, mais ne constituent pas une signature de l'autorité ni une preuve de conformité juridique.

### Éditions du calendrier

Le calendrier est versionné séparément des instantanés. Il associe un instantané à une plage de validité juridique (date d'effet). Une édition de calendrier est un ensemble cohérent de plages et de règles de passage. Modifier des dates, corriger une référence à un instantané ou ajouter une réforme produit une nouvelle édition ; les simulations existantes conservent l'ancienne édition. Distinguer :

- date de publication du texte ;
- date d'entrée en vigueur / effet juridique, qui peut différer ou être rétroactive ;
- date de saisie/validation du référentiel dans l'application ;
- date de calcul et horizon de projection ;
- dispositions d'application dépendant du statut, du groupe ou d'une cohorte (date d'engagement, classement acquis, etc.).

Un calendrier représente le régime général applicable à une date ; une disposition transitoire peut maintenir une règle antérieure pour une personne précise. Une seule plage ne résout donc pas toutes les situations. Les exceptions et régimes dérogatoires sont des règles explicites, datées et vérifiées, non une simple superposition de grilles.

## 5. Éditeur du référentiel réglementaire

Espace distinct du dossier individuel, en lecture seule pour les versions figées. Hiérarchie de navigation : statut > groupe > sous-groupe > carrière > grades > échelons. Plusieurs sous-groupes peuvent utiliser la même structure de carrière, comme dans les CSV actuels. L'éditeur permet de changer les paramètres de la structure commune ou de créer une exception propre au sous-groupe, en montrant les carrières affectées.

| Onglet | Paramètres |
|---|---|
| Statuts et groupes | Identifiants, codes, libellés, ordre, catégories et périmètre |
| Sous-groupes | Rattachement au groupe et à la structure de carrière, exceptions |
| Grades | Code, niveau général/supérieur, ordre, correspondances |
| Échelons | Ordre, numéro, points, bornes et échelon maximal |
| Classement initial et stage | Grade/échelon de base, durée, réduction, initiation, bonification, computation fictive |
| Avancements | Échelon, délai depuis début de carrière/avancement, promotion/avancement en traitement, formation, examens, âge, rang utile et conditions cumulatives |
| Accessoires | Conditions et règles de calcul, dont supplément 55 ans ; autres accessoires non implémentés à ce stade |
| Bases légales | Texte, article, URL officielle, dates, interprétation, justification et lien vers la règle |
| Réformes | Correspondance des anciennes et nouvelles situations, délais et droits à conserver |

Le moteur 0.2 contient encore des règles codées en Python : délai initial de 12 mois puis 24 mois d'échelon, modalités de changement de grade/simultanéité, report mensuel, bonification, exceptions enseignement/transport et supplément 55 ans. Ces règles ne deviennent pas éditables par simple remplacement des CSV. Les extraire progressivement dans des paramètres typés et des politiques identifiées par le moteur, en conservant la parité avec 0.2. Un éditeur ne doit pas proposer comme opérationnel un paramètre non interprété.

Utiliser des conditions structurées, opérateurs autorisés et types de règles explicitement implémentés (p. ex. ancienneté >= N mois, examen requis, formation accomplie, dispense d'âge, délai depuis dernier avancement). Pas de Python, JavaScript, SQL ni formule arbitraire exécutée à partir du catalogue. Les règles plus complexes nécessitent une nouvelle politique implémentée et testée ; si une règle n'est pas prise en charge, refuser le calcul automatique concerné avec diagnostic.

Validation avant gel : unicité, références et liens cohérents, ordres consécutifs lorsque la politique l'exige, points croissants selon la règle, initialisations valides, transitions sans cycle ni destination absente, conditions et unités valides, politique de simultanéité déterminée, cohérence des exceptions et des sources. Prévisualisation de la différence et tests de cas de référence avant validation métier. Validation technique et juridique sont deux états distincts ; un catalogue personnalisé reste indicatif.

## 6. Calendrier et modes de calcul

Dans SQLite, utiliser des intervalles semi-ouverts [début inclus, fin exclue). L'interface française peut présenter une fin incluse et la convertir lors de la saisie ; une fin vide signifie « sans terme renseigné », pas preuve que le droit restera inchangé. Pas de chevauchement ni ambiguïté au sein d'une édition. Une lacune est autorisée comme information explicite mais interdit un calcul historique dans cette période ; aucune sélection silencieuse de la version la plus proche.

Exemple fictif, non juridique :

| Début inclus | Fin incluse (UI) | Référentiel |
|---|---|---|
| 01.01.2018 | 31.12.2021 | R1 |
| 01.01.2022 | 31.07.2026 | R2 |
| 01.08.2026 | sans terme renseigné | R3 |

Lors de la création d'une version à effet au 01.01.2028, l'éditeur propose de scinder la dernière plage dans un brouillon de nouvelle édition. Il ne modifie pas l'ancien calendrier. Vérifier la jonction et le mécanisme de réforme avant de valider.

Trois modes explicites :

1. **Référentiel fixe** : calcul sur un instantané choisi, quelles que soient les dates (comportement 0.2). Importer les CSV 0.2 comme « règles au 01.08.2026 », sans prétendre qu'ils décrivent le droit historique. Aucun calendrier historique inventé.
2. **Historique selon le calendrier** : utiliser les dispositions pertinentes à chaque fait juridique et événement, dans l'édition de calendrier sélectionnée. Arrêt explicite si une plage ou une transition indispensable manque.
3. **Historique + projection** : mêmes exigences historiques, puis projection selon une hypothèse expressément choisie pour l'avenir (dernier référentiel connu prolongé ou scénario prospectif). Date limite/horizon et hypothèse inscrits dans la fiche. Une version future prévue n'est pas forcément du droit en vigueur.

Le choix du mode n'est pas rétroactif sur les révisions existantes. L'interface et les exports indiquent toujours le mode, la ou les versions, les dates de référence et les limites.

## 7. Extension du moteur : événements de réforme

Le moteur actuel reçoit un Referentiel unique et s'arrête au dernier échelon ; il ne sait pas traverser les réformes. Une modification de grille peut toucher un agent même en l'absence d'avancement prévu. Le moteur temporel doit traiter les frontières de calendrier comme événements de première classe :

- déterminer le référentiel et les règles applicables au recrutement, au classement initial et aux périodes computables selon leur fait générateur légal ; ne pas supposer que le début fictif représente un droit acquis historiquement ;
- maintenir un état complet : statut, groupe, sous-groupe, grade, échelon, points, date de début de carrière, dates d'ancienneté pertinentes, dernier avancement, échéance, dispenses, formations/examens, accessoires et droits maintenus ;
- calculer la prochaine date candidate (échelon, grade, condition, supplément, réforme) ; si une réforme survient avant ou le même jour, appliquer la priorité légalement définie et recalculer les échéances. Ne pas supprimer ni doubler un événement de même date ;
- appliquer une politique de passage explicite : maintien du grade/échelon, correspondance, reclassement, conservation/réinitialisation de l'ancienneté, droits acquis, règles transitoires et traitement des situations hors grille. Si la situation n'est pas couverte, suspendre la simulation à la frontière avec motif ;
- enregistrer la règle source, les versions avant/après, les faits, la justification et l'ordre des événements ; contrôler la progression du temps et borner le nombre d'événements ;
- poursuivre jusqu'à l'horizon choisi, même si le plafond de la grille précédente était atteint, car une réforme ultérieure peut ouvrir une nouvelle progression.

Ne pas calculer une carrière complète avec R1 puis remplacer les points ligne à ligne par R2 : cela ne respecte ni les reclassements ni les délais. Les politiques de passage sont versionnées dans le calendrier et testées séparément. La simple conservation du même grade/échelon n'est autorisée que si une politique explicite la prévoit.

## 8. Édition de carrière et reprise

Le tableau éditable représente une **fiche de travail**, non une mutation des événements du moteur. L'utilisateur peut modifier la date, le grade, l'échelon, les points, les primes et les remarques, ajouter ou supprimer des lignes et annoter la justification. Contrôles structurels (types, dates, ordre, valeurs) bloquants ; alertes de cohérence statutaire non bloquantes pour une correction manuelle justifiée. Une modification de grade/échelon peut proposer les points de la grille applicable ; ne jamais écraser une valeur manuelle ni recalculer les lignes suivantes sans action explicite. Une situation hors grille doit être identifiée comme telle, pas ajoutée au référentiel global.

Trois commandes distinctes :

- Recalculer depuis les paramètres : nouvelle révision automatique, conserver la précédente et proposer une comparaison.
- Modifier la fiche : nouvelle révision manuelle dérivée, sans propagation implicite.
- Recalculer à partir d'une situation : futur moteur de reprise ; saisir/confirmer tous les champs d'état nécessaires (ancienneté, date du dernier avancement, échéance, dispense utilisée, droits maintenus, etc.), pas seulement grade/échelon/points. Conserver les lignes antérieures, distinguer la reprise automatique et tracer son contexte.

Les lignes portent une provenance AUTO, MANUEL_AJOUT, MANUEL_MODIF ou REPRISE_AUTO, et le lien vers la version/ligne d'origine lorsqu'il existe. Les suppressions sont identifiables dans la comparaison ou le journal de modifications. Les révisions enregistrées ne sont pas un journal inviolable ; le propriétaire du fichier SQLite peut le modifier.

## 9. Exports fidèles aux versions enregistrées

Créer un modèle de présentation FicheSnapshot comprenant identité, paramètres, périodes et totaux, lignes canoniques (date unique + nature + ordre permettant de présenter Date/Échéance), primes, remarques, hypothèses, motif de fin, références légales et contexte de version. Les PDF et Excel doivent rendre ce modèle directement, et non rappeler calculer, supplement_55 ou bases_legales sur le catalogue courant. Pour une fiche manuelle, afficher clairement « Fiche modifiée manuellement » et signaler les lignes concernées. Conserver les avertissements non officiels. Les références et libellés archivés sont ceux de la version utilisée au calcul, même si la source est modifiée plus tard.

La version 0.2 demeure la référence de présentation pour un calcul fixe automatique. Les données en mémoire et les versions sauvegardées utilisent le même contrat de fiche ; cela évite deux voies d'export divergentes. Les fichiers exportés restent sous le contrôle de l'utilisateur.

## 10. Sécurité locale et sauvegardes

Base dans le répertoire de données utilisateur ou espace de travail choisi sur disque local, permissions appropriées, transactions atomiques et clés étrangères SQLite activées sur chaque connexion. Prévoir sauvegarde cohérente via API SQLite Backup, restauration testée, migrations transactionnelles avec sauvegarde préalable, intégrité, contrôle des paquets importés, limites de taille, aucune ouverture d'un script de migration fourni par un tiers. Une base standard n'est pas chiffrée ; les données et sauvegardes nécessitent des mesures locales (compte OS, chiffrement du disque, politique de rétention, etc.). Étudier SQLCipher ou une solution équivalente ultérieurement, sans promettre de chiffrement tant qu'il n'est pas implémenté et testé. Effacement logique du dossier et de ses révisions ne garantit pas la disparition des copies, sauvegardes ou traces disque ; ne pas promettre un effacement physique. Pas de noms ni données individuelles dans les logs/rapports d'erreur.

Les données réglementaires seules sont exportables sous un format de paquet versionné et vérifié. Les paquets de règles personnalisés ne doivent pas contenir de dossiers ni déclencher d'exécution arbitraire. Prévoir politique de provenance et de confiance ; une signature de paquet peut être étudiée mais ne certifie pas l'interprétation juridique.

## 11. Ordre de réalisation

| Étape | Livrable et critère de passage |
|---|---|
| D1 | Prototype Qt Windows/Linux ; préserver moteur 0.2 |
| D2 | Packaging, lancement hors réseau et vérification des licences et dépendances |
| D3 | Contrats de domaine, SQLite/migrations, sauvegarde/restauration, import du catalogue fixe 0.2 ; parité exacte moteur |
| D4 | Gestion des dossiers, révisions automatiques sauvegardées, réouverture et exports fidèles sans recalcul |
| D5 | Modèle de fiche commun et éditeur de lignes, comparaison, provenance, suppression et révision manuelle |
| D6 | Éditeur de référentiel et validation/gel des snapshots ; mode fixe sur un catalogue personnalisé, tests de parité |
| D7 | Éditeur calendrier et résolution des plages, comparaison des éditions, contrôles de couverture ; pas encore de prétention à un calcul historique complet |
| D8 | Politiques de réforme et moteur temporel, cas historiques documentés et tests de frontières ; activer uniquement les régimes pris en charge |
| D9 | Reprise depuis une situation, scénarios comparés, revue sécurité locale, validation métier et bêta desktop |

Tests indispensables : snapshots immuables, correction rétroactive sans changement de révision ancienne, import/export du seul catalogue, réouverture hors réseau, échec/rollback d'une migration, restauration cohérente, exactitude du PDF/XLSX après ajout/modification/suppression, date frontière et chevauchement, lacunes, changement de points sans avancement, suppression d'un grade, maintien d'ancienneté, réforme le même jour qu'un avancement, réouverture du plafond, règles de cohorte et arrêt si transition inconnue. Les exemples de réformes doivent être fictifs jusqu'à leur validation sur les textes légaux.

Ce plan ne fournit ni base de données active, ni règles historiques nouvelles. Les règles de 0.2 restent inchangées. Les décisions proposées (SQLite local mono-utilisateur, snapshots complets et intervalles semi-ouverts) sont des choix d'architecture à confirmer par les essais ; elles n'imposent pas de changer le comportement des éditions web.

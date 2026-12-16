# Carrières LU Desktop — prototype natif

Base : release/0.2, commit a6065b2f9a615c5b23560132d043cf67f00f31b5. Branche expérimentale experiment/desktop-qt, non reliée à Railway. Le code web et les branches stables ne sont pas modifiés. Ce prototype n'est pas une nouvelle version publique.

## Architecture

Qt Widgets (PySide6-Essentials, sans QtWebEngine) -> desktop/service.py -> moteur app/engine, contrôles app/validation_formulaire, données CSV, références et exports PDF/XLSX de la version 0.2. Aucun FastAPI, Uvicorn, serveur local, navigateur embarqué, CDN ni compte utilisateur nécessaires au lancement. Les libellés de présentation NATURES/FINS sont repris à l'identique du web pour ce prototype ; factoriser les constantes et la construction du dossier entre interfaces avant une maintenance durable. Pas de modification des règles légales (01.08.2026).

L'interface native en français propose les statuts, groupes et sous-groupes, dates, périodes, examens et formations, résultat détaillé, hypothèses et références, exports explicites vers un fichier choisi. Les dates sont saisies au format JJ-MM-AAAA, avec conversion automatique de huit chiffres (01012020 devient 01-01-2020) et validation en cours de saisie. Le moteur reçoit les dates ISO. La période automatique de service provisoire/d'initiation est affichée dès la saisie et suit les modifications de durée/réduction. Les nom, prénom et matricule sont obligatoires ; les employeurs restent facultatifs. Les identifiants sont traités localement ; recalcul obligatoire après modification. Enregistrement explicite en SQLite avec révisions, recherche par matricule, nom et prénom et réouverture sans recalcul. Aucun enregistrement automatique, télémétrie, mise à jour automatique ni ouverture automatique des liens. Les liens légaux sont affichés en texte et présents dans les documents. Le bouton Nouveau dossier réinitialise les champs ; il ne supprime pas les fichiers exportés, ni ne garantit l'effacement physique de la mémoire, du presse-papiers ou des traces OS.

## Essayer sur Windows

Installer Python 3.12 x86-64 et Git, puis dans PowerShell :

```powershell
git clone --branch experiment/desktop-qt --single-branch https://github.com/Morgon123/carrieres-lu.git carrieres-lu-desktop
cd carrieres-lu-desktop
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe -m desktop
```

## Essayer sur Linux

Utiliser Python 3.12 et une distribution glibc >= 2.34 x86-64 avec bibliothèques graphiques Qt/X11 ou Wayland disponibles. Par exemple une distribution récente de Linux Mint. Selon l'installation, installer les bibliothèques système requises par le plugin graphique Qt. Le conteneur Alpine du web n'est pas la cible desktop.

```bash
git clone --branch experiment/desktop-qt --single-branch https://github.com/Morgon123/carrieres-lu.git carrieres-lu-desktop
cd carrieres-lu-desktop
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-desktop.txt
.venv/bin/python -m desktop
```

L'installation initiale télécharge les dépendances ; le fonctionnement du prototype n'exige aucune connexion. Tester avec des données fictives, y compris sans réseau.

## Tests et limites

Le workflow desktop-qt.yml installe uniquement les dépendances desktop et pypdf de test sur Windows/Linux, lance les tests Qt hors écran, compare des simulations B1 au moteur direct, valide les exports nominatifs, l'enseignement, les erreurs, le recalcul et l'effacement des champs, et audite les dépendances Python déclarées. Le test bloque la création de sockets Python pendant les calculs/exports ; ce n'est pas un audit complet des bibliothèques natives ou des activités du système d'exploitation. Les tests hors écran ne remplacent pas un essai graphique interactif.

Pas encore d'installateur, de signature de code ni de sauvegarde/restauration guidée de la base. Le prototype portable est construit et vérifié par le workflow desktop-build.yml ; voir les résultats du build avant téléchargement. Les exports conservent le moteur et la mise en page de 0.2 ; le PDF desktop contient le nom et les employeurs en texte non interactif, sans champs AcroForm. Les dates des documents conservent le format de la fiche web. Tester les cas longs et les caractères non pris en charge. La validation métier des carrières reste identique à 0.2. Les documents enregistrés peuvent être copiés ou synchronisés par le système ou l'utilisateur : l'application n'impose pas de chiffrement des fichiers ou de contrôle d'accès.

Avant distribution : emballage par plateforme (p. ex. PyInstaller en dossier, données CSV incluses), vérification de la compatibilité des distributions, licences et notices de redistribution Qt/PySide (LGPLv3/GPLv3 ou commerciale selon composants), audit des bibliothèques natives, tests hors réseau et test réel de l'exécutable, procédure de mise à jour manuelle des règles et dépendances. Les activités de support, distribution et éventuelles futures mises à jour devront être analysées séparément au regard de la confidentialité. Ne pas présenter ce prototype comme une certification de conformité.

## Évolution prévue

Voir l'[architecture cible desktop](architecture_desktop.md) et le [modèle logique SQLite](modele_donnees_desktop.md) pour les dossiers sauvegardés, la modification des lignes, le référentiel éditable et le calendrier des réformes. Ces documents définissent le plan de réalisation ; le prototype utilise une première base de dossiers et calcule toujours selon les règles fixes de la version web 0.2. L'édition manuelle des lignes, le référentiel daté et le moteur temporel restent à réaliser.

## Construction portable

Le [workflow Construction desktop portable](https://github.com/Morgon123/carrieres-lu/actions/workflows/desktop-build.yml) construit les paquets Windows x64 et Linux x64 (runner Ubuntu 24.04), avec PyInstaller en mode onedir. Il vérifie la simulation et les exports du programme gelé hors du dépôt avant de publier les archives en tant qu'artefacts CI. La recette Linux exige un espace de noms réseau isolé ; la recette Windows bloque les sockets Python lors du calcul, mais ne constitue pas un contrôle exhaustif du trafic natif. Aucun résultat de recette n'est considéré réussi avant la fin effective du job.

Télécharger les artefacts du build réussi depuis GitHub Actions (connexion GitHub requise), extraire l'archive extérieure de GitHub puis l'archive ZIP/TAR.GZ du programme. Conserver intégralement le dossier CarrieresLU. Vérifier le fichier SHA-256 fourni. Les paquets sont expérimentaux, non signés et conservés 30 jours par Actions ; la revue des licences et des dépendances natives reste requise avant diffusion à des tiers. Compatibilité Linux à vérifier sur la distribution cible ; le paquet construit sous Ubuntu 24.04 n'est pas garanti sur des distributions plus anciennes.

Construction manuelle depuis un environnement Python 3.12 x64 propre : `python -m pip install -r requirements-desktop-build.txt` puis `python scripts/build_desktop.py`. Résultat dans dist/CarrieresLU. Les données incluses sont les sept CSV nécessaires au référentiel et aux bases légales ; aucune donnée de dossier. Ne pas modifier le référentiel dans le paquet. Les changements de paramètres et le calendrier sont des fonctionnalités futures.

## Base locale — prototype desktop 0.2

Le lancement normal crée ou ouvre dossiers.sqlite3 via QStandardPaths.AppLocalDataLocation : sous le répertoire de données locales de l'utilisateur Windows ou sous XDG_DATA_HOME (par défaut ~/.local/share) sur Linux, dans le répertoire de Carrières LU Desktop. Le répertoire est distinct de l'exécutable ; remplacer le dossier portable ne remplace pas la base. Les tests injectent une base temporaire ou en mémoire.

Le matricule est un texte de exactement 13 chiffres ASCII (zéros initiaux conservés), clé primaire unique. Nom et prénom sont obligatoires. Aucun contrôle de clé officielle ni de concordance avec la naissance : ce prototype n'est pas un validateur du registre national. Le matricule n'est pas ajouté aux PDF/XLSX. Le nom complet y reste Prénom Nom. Un dossier ouvert conserve son matricule ; pour un matricule déjà existant, ouvrir le dossier au lieu de créer un doublon.

Calculer, puis Enregistrer crée une révision. La base conserve les entrées, le résultat structuré, la fiche de présentation, le hash des CSV, la version du moteur et les PDF/XLSX effectivement générés, dans une transaction. La liste présente un dossier par matricule et permet de choisir une révision. Les recherches partielles sont littérales et cumulatives ; les noms sont insensibles aux accents et à la casse. Une nouvelle simulation pour un dossier existant propose la création d'une révision ou le remplacement explicite de la révision ouverte (voir 0.2.1 ci-dessous). La réouverture affiche la fiche et les documents sauvegardés sans recalculer. Ce stockage des documents est une solution intermédiaire de fidélité ; le futur éditeur de lignes utilisera le modèle de fiche commun prévu dans l'architecture cible. La version 1 du schéma refuse les bases inconnues ou plus récentes ; aucune réinitialisation automatique.

La base et les exports ne sont pas chiffrés. Le matricule est une donnée personnelle particulièrement identifiante. Les essais doivent utiliser uniquement des données fictives. Pas d'usage administratif réel avant les contrôles d'accès, sauvegarde/restauration, chiffrement approprié et autorisations nécessaires. La suppression confirmée d'un dossier supprime ses révisions dans SQLite mais ne supprime pas les exports et sauvegardes ni ne garantit l'effacement physique. Pour sauvegarder manuellement, fermer toutes les instances de l'application avant de copier la base vers un support protégé. Ne pas placer la base sur un partage réseau ou dans un dossier synchronisé. La restauration guidée et le catalogue réglementaire historisé restent des étapes ultérieures.

## Révision desktop 0.2.1

- Saisie de bonification : champs de date intégrés dans les limites des cellules, marges et hauteur adaptées. Typographie générale réduite d'un pixel, tableaux de résultat conservés à 13 px pour les valeurs.
- Conditions et bases légales : titres en gras, rubriques séparées, notes et liens officiels cliquables. Ouverture externe dans le navigateur uniquement après clic ; seules les URL HTTPS des trois domaines légaux du catalogue actuel sont autorisées. Les anciennes fiches sont rendues à partir de leur texte sauvegardé, sans recalcul ; les nouvelles fiches conservent aussi leurs rubriques structurées.
- Enregistrer sur un dossier existant : « Nouvelle révision » (par défaut), « Écraser la révision » (remplacement définitif du contenu de la révision ouverte), ou Annuler. Le remplacement conserve le numéro de révision et actualise l'horodatage de son enregistrement. Les autres résultats, entrées et documents ne changent pas.
- La liste des dossiers permet de supprimer la révision sélectionnée après confirmation. La dernière révision ne peut être supprimée seule : utiliser « Supprimer le dossier ». Les liens de parenté qui désignaient une révision supprimée ou remplacée sont détachés, car leur état source exact n'existe plus. Le contenu des révisions dérivées est conservé. Le nom de la liste reste celui de la dernière révision par numéro.
- Schéma SQLite 1 inchangé ; aucune conversion nécessaire. Fermer toutes les instances et sauvegarder le fichier de base avant remplacement de l'application. Les actions destructives ne suppriment pas les fichiers déjà exportés ni les sauvegardes. Une seule instance recommandée ; pas de verrouillage multi-utilisateur ni journal d'audit inviolable.

Ce prototype reste destiné aux données fictives. L'édition manuelle des lignes de carrière et la gestion du référentiel daté ne sont pas introduites par cette révision.

## Révision desktop 0.2.2

Interface compacte : police générale 13 px, titre 20 px, champs de saisie plus courts et moins hauts. Les valeurs des tableaux de résultat restent à 13 px. Les cellules de date de bonification ont une hauteur de ligne de 40 px et un champ d'au moins 30 px ; vérifier le rendu réel selon la mise à l'échelle Windows.

La liste des dossiers ouvre directement la dernière révision (numéro le plus élevé). Un sélecteur commun au-dessus des onglets Situation individuelle, Résultat et Conditions et bases légales permet de changer de révision sans recalcul et sans changer d'onglet. En cas de modifications non enregistrées, demander confirmation ; annuler restaure la sélection précédente. Après suppression de la révision ouverte, ouvrir la dernière révision restante. La dernière révision reste protégée par la commande distincte de suppression du dossier.

Menus Dossier et révisions (Enregistrer, Ouvrir un dossier, Recharger la révision sélectionnée, Supprimer la révision sélectionnée, Supprimer le dossier ouvert) et Exporter (Excel/PDF). Ctrl+S et Ctrl+O. Les deux boutons principaux Nouveau dossier et Calculer la carrière sont côte à côte à gauche. Aucun changement de schéma SQLite ou du moteur.

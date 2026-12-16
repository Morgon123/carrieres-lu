# Carrières LU Desktop — prototype natif

Base : release/0.2, commit a6065b2f9a615c5b23560132d043cf67f00f31b5. Branche expérimentale experiment/desktop-qt, non reliée à Railway. Le code web et les branches stables ne sont pas modifiés. Ce prototype n'est pas une nouvelle version publique.

## Architecture

Qt Widgets (PySide6-Essentials, sans QtWebEngine) -> desktop/service.py -> moteur app/engine, contrôles app/validation_formulaire, données CSV, références et exports PDF/XLSX de la version 0.2. Aucun FastAPI, Uvicorn, serveur local, navigateur embarqué, CDN ni compte utilisateur nécessaires au lancement. Les libellés de présentation NATURES/FINS sont repris à l'identique du web pour ce prototype ; factoriser les constantes et la construction du dossier entre interfaces avant une maintenance durable. Pas de modification des règles légales (01.08.2026).

L'interface native en français propose les statuts, groupes et sous-groupes, dates, périodes, examens et formations, résultat détaillé, hypothèses et références, exports explicites vers un fichier choisi. Les dates sont saisies au format AAAA-MM-JJ. Les noms et employeurs sont traités directement en mémoire locale ; recalcul obligatoire après modification. Aucun historique, dossier enregistré automatiquement, télémétrie, mise à jour automatique ni ouverture automatique des liens. Les liens légaux sont affichés en texte et présents dans les documents. Le bouton Nouveau dossier réinitialise les champs ; il ne supprime pas les fichiers exportés, ni ne garantit l'effacement physique de la mémoire, du presse-papiers ou des traces OS.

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

Pas encore d'exécutable autonome, d'installateur, de signature de code ni de sauvegarde/reprise de dossier. Les exports utilisent les limites de caractères et de mise en page de 0.2 ; tester les cas longs et les caractères non pris en charge. La validation métier des carrières reste identique à 0.2. Les documents enregistrés peuvent être copiés ou synchronisés par le système ou l'utilisateur : l'application n'impose pas de chiffrement des fichiers ou de contrôle d'accès.

Avant distribution : emballage par plateforme (p. ex. PyInstaller en dossier, données CSV incluses), vérification de la compatibilité des distributions, licences et notices de redistribution Qt/PySide (LGPLv3/GPLv3 ou commerciale selon composants), audit des bibliothèques natives, tests hors réseau et test réel de l'exécutable, procédure de mise à jour manuelle des règles et dépendances. Les activités de support, distribution et éventuelles futures mises à jour devront être analysées séparément au regard de la confidentialité. Ne pas présenter ce prototype comme une certification de conformité.

## Évolution prévue

Voir l'[architecture cible desktop](architecture_desktop.md) et le [modèle logique SQLite](modele_donnees_desktop.md) pour les dossiers sauvegardés, la modification des lignes, le référentiel éditable et le calendrier des réformes. Ces documents définissent le plan de réalisation ; le prototype actuel reste sans persistance et calcule toujours selon les règles fixes de 0.2.

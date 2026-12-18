# Carrières LU — Rust / Slint, prototype 0.1.2

Branche expérimentale indépendante de desktop 0.3 (commit fb3fb1a44a58c0a678879015ef0ef52fa1e8d1fe).
Le moteur, l'interface Slint, la persistance SQLite et les exports s'exécutent en Rust ; Python n'est utilisé que comme oracle de regression au moment des tests. Aucune connexion au web n'est requise pour le calcul ou les exports.

## Windows x64

Extraire l'archive du workflow Rust Slint — Windows x64 ; lancer CarrieresLU-Rust.exe. Pas de Python ni Qt à installer. L'exécutable expérimental n'est pas signé. N'utiliser que des données fictives : SQLite et les fichiers exportés ne sont pas chiffrés. L'application n'est pas validée juridiquement pour usage administratif.

## Données

Le prototype crée sa propre base dans `%LOCALAPPDATA%/Carrieres LU Rust/dossiers.sqlite3`, distincte du prototype Qt. Pour essayer une base Qt, fermer Qt, faire une copie de la base et exécuter `CarrieresLU-Rust.exe --database "chemin-vers-copie.sqlite3"`. Ne pas partager le même fichier entre prototypes. Le schéma SQLite 2 et les structures JSON s'alignent sur Qt 0.3, y compris les documents archivés. Une base v1 est sauvegardée avant migration. Sauvegarder indépendamment avant toute expérimentation.

## Fonctionnalités

Personne enregistrée avant calcul ; recherche littérale par matricule, nom et prénom ; révisions numérotées par personne, sans réutilisation après suppression ; sélection de la dernière révision par défaut ; création, remplacement, description, suppression et rechargement ; calcul avec périodes, examens, formations et supplément à 55 ans ; conditions et bases légales cliquables ; export PDF fixe et XLSX avec feuille Conditions. Les exports Rust ont une mise en page propre, non identique aux modèles Qt, et le PDF emploie les polices Helvetica standard (WinAnsi ; certains caractères hors de cette gamme sont remplacés).

La version 0.1.1 présente les choix de sauvegarde et les confirmations dans une fenêtre modale centrée. La description reste facultative ; Annuler conserve le résultat non enregistré. Tant que la fenêtre est ouverte, la navigation et les actions sur les autres dossiers sont bloquées. Le format de la base reste inchangé.

La version 0.1.2 affiche les erreurs de date en regard des champs (sous la date de chaque période de bonification). Les erreurs disparaissent à la correction et les dates obligatoires manquantes sont signalées à la validation. Le calcul reste bloqué tant que les dates ne sont pas valides. Windows essaie le rendu graphique accéléré FemtoVG ; si le pilote échoue à initialiser la fenêtre, le processus de lancement relance automatiquement l’application avec le rendu logiciel, avant toute interaction. Un processus parent léger attend la fermeture. Aucune relance après un échec en cours d’utilisation. Pour forcer le rendu logiciel sous PowerShell : `$env:SLINT_BACKEND="winit-software"; .\CarrieresLU-Rust.exe`. La liste des dossiers crée seulement les lignes visibles ; la recherche automatique est temporisée de 180 ms, et le bouton Recherche reste immédiat. La base et le moteur de calcul sont inchangés.

## Construction et tests

Depuis la racine, générer les cas de référence avec `python rust-desktop/scripts/oracle.py oracle.json` (dépendances Python openpyxl et reportlab). Définir `CARRIERES_ORACLE` au chemin absolu de oracle.json. Dans rust-desktop :

- `cargo test --locked --test parity -- --nocapture`
- `cargo build --locked --release`
- `carrieres-lu-rust --self-test DOSSIER_DE_RECETTE` (exécutable natif, données fictives)
- `carrieres-lu-rust --headless-test DOSSIER_DE_RECETTE` (rendu logiciel, captures PPM)

Les tests comparent les résultats structurés et les fiches de tous les sous-groupes aux résultats Python (oracle 0.3), testent la validation et la persistance, puis vérifient les documents générés avec des lecteurs indépendants. La parité visuelle, les interactions humaines et les données de l'utilisateur restent à valider avant diffusion.

Interface réalisée avec [Slint](https://slint.dev/) 1.12.1. Vérifier les conditions de licence de Slint et des autres dépendances avant toute distribution publique.

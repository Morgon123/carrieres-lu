# Carrières LU — Rust / Slint, prototype 0.1.3

Branche expérimentale indépendante de desktop 0.3 (commit fb3fb1a44a58c0a678879015ef0ef52fa1e8d1fe).
Le moteur, l’interface Slint, la persistance SQLite et l’export PDF s’exécutent en Rust. Python sert uniquement aux tests. Le calcul et l’export fonctionnent hors ligne.

## Windows x64

Extraire l'archive du workflow Rust Slint — Windows x64 et lancer CarrieresLU-Rust.exe. Pas de Python ni Qt à installer. L'exécutable expérimental n'est pas signé. N'utiliser que des données fictives. SQLite et les fichiers exportés ne sont pas chiffrés. L'application n'est pas validée juridiquement pour usage administratif.

## Données

Le prototype crée sa propre base dans `%LOCALAPPDATA%/Carrieres LU Rust/dossiers.sqlite3`, distincte du prototype Qt. Pour essayer une base Qt, fermer Qt, faire une copie de la base et exécuter `CarrieresLU-Rust.exe --database "chemin-vers-copie.sqlite3"`. Ne pas partager le même fichier entre prototypes. Le schéma SQLite 2 et les structures JSON restent compatibles en lecture avec les dossiers Qt 0.3. L’ancienne colonne de classeur reste vide pour les révisions créées ou remplacées. L’ouverture d’une révision ne modifie aucun document archivé. Une base v1 est sauvegardée avant migration. Sauvegarder indépendamment avant toute expérimentation.

## Utilisation

1. Dans **Dossier et révisions**, choisir **Nouveau dossier**. Saisir le matricule, le nom, le prénom et la date de naissance. **Enregistrer la personne** contrôle uniquement ces quatre champs et crée la personne.
2. Dans **Situation individuelle**, renseigner la carrière puis cliquer sur **Calculer la carrière**. Les contrôles de carrière ont lieu à ce moment. Les messages s’affichent à côté des champs concernés ou sous les cellules de bonification. Modifier un champ efface son message. Le prochain calcul vérifie les corrections.
3. Dans **Résultat**, **Enregistrer** ouvre la même fenêtre que la commande du menu. Créer une révision ou remplacer celle qui est ouverte. La description est facultative. **Annuler** conserve le calcul en cours.
4. **Exporter** enregistre un PDF fixe. **Conditions et hypothèses** et **Bases légales** commencent chacune sur une nouvelle page. Les références sont cliquables. Les anciennes révisions structurées bénéficient de la nouvelle mise en page sans recalcul. Lorsqu’une archive ne permet pas cette conversion, son PDF original reste disponible. Les polices Helvetica standard utilisent WinAnsi et certains caractères hors de cette gamme sont remplacés.

**Dossiers enregistrés** permet de rechercher une personne par matricule, nom et prénom. La dernière révision s’ouvre par défaut. La liste en haut de **Situation individuelle** et de **Résultat** permet d’en choisir une autre. Le menu permet de recharger, renommer et supprimer une révision. La numérotation est propre à chaque personne. Les numéros supprimés ne sont pas réutilisés.

## Affichage

Windows essaie le rendu graphique accéléré FemtoVG. Si le pilote échoue à initialiser la fenêtre, le processus de lancement relance automatiquement l’application avec le rendu logiciel, avant toute interaction. Un processus parent léger attend la fermeture. Aucune relance après un échec en cours d’utilisation. Pour forcer le rendu logiciel sous PowerShell : `$env:SLINT_BACKEND="winit-software"; .\CarrieresLU-Rust.exe`. La liste des dossiers crée seulement les lignes visibles. La recherche automatique est temporisée de 180 ms, et le bouton Recherche reste immédiat. La base et le moteur de calcul sont inchangés.

## Construction et tests

Depuis la racine, générer les cas de référence avec `python rust-desktop/scripts/oracle.py oracle.json` (dépendances Python openpyxl et reportlab). Définir `CARRIERES_ORACLE` au chemin absolu de oracle.json. Dans rust-desktop :

- `cargo test --locked --test parity -- --nocapture`
- `cargo build --locked --release`
- `carrieres-lu-rust --self-test DOSSIER_DE_RECETTE` (exécutable natif, données fictives)
- `carrieres-lu-rust --headless-test DOSSIER_DE_RECETTE` (rendu logiciel, captures PPM)

Les tests comparent les résultats structurés et les fiches de tous les sous-groupes aux résultats Python (oracle 0.3), testent la validation et la persistance, puis vérifient les sauts de page et les liens PDF avec pypdf. La parité visuelle, les interactions humaines et les données de l'utilisateur restent à valider avant diffusion.

Interface réalisée avec [Slint](https://slint.dev/) 1.12.1. Vérifier les conditions de licence de Slint et des autres dépendances avant toute distribution publique.

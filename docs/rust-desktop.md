# Carrières LU — Rust / Slint, prototype 0.2.2

## Démarrage sous Windows x64

Extraire l’archive, puis lancer **CarrieresLU-Rust.exe**. Le calcul, la gestion des dossiers et la récupération fonctionnent hors ligne. L’exécutable expérimental n’est pas signé. Utiliser des données fictives. Les résultats restent à vérifier avant toute utilisation administrative.

La version 0.2.2 ouvre directement les coffres chiffrés et les sauvegardes des versions 0.2.0 et 0.2.1. Avant la mise à jour, sauvegarder les dossiers avec la version actuelle et fermer l’application. Le format du coffre et les règles de calcul restent inchangés.

## Choisir un mode

- **Simulation rapide** permet de saisir la date de naissance et la carrière sans nom ni matricule. Aucun dossier n’est enregistré. La fermeture et le retour à l’accueil mettent fin à la simulation. Les PDF que vous choisissez d’exporter restent sur le disque.
- **Gestion de dossiers** conserve sur cet appareil les personnes, les carrières, leurs révisions et les PDF archivés dans une base SQLCipher.

## Confidentialité et sécurité

La notice est accessible depuis l’accueil et le menu **Aide**. Le calcul et le stockage sont locaux. Carrières LU n’envoie pas les dossiers à l’éditeur et ne collecte pas de statistiques d’utilisation. Un clic sur une référence juridique ouvre un site externe dans le navigateur. Les services de synchronisation configurés sur le poste peuvent copier des fichiers vers d’autres appareils.

- **L’application** chiffre les dossiers et les sauvegardes, limite les données exportées et verrouille le coffre. Elle ne décide pas qui est habilité à consulter un dossier.
- **L’utilisateur** protège sa session Windows et ses secrets, vérifie les destinataires et utilise des emplacements et des outils de transmission approuvés. Verrouiller le poste avant de s’absenter.
- **L’organisation** valide l’usage professionnel, définit les habilitations, protège et met à jour les postes, organise les sauvegardes et les tests de restauration et fixe les durées de conservation. Respecter ses consignes pour les copies et leur suppression. Pendant cette phase expérimentale, utiliser des dossiers fictifs.

**Les PDF exportés ne sont pas chiffrés.** Ils contiennent les dates de naissance et de carrière, les employeurs renseignés, les résultats et, en mode dossiers, le nom et le prénom. Même une simulation peut permettre d’identifier une personne. Vérifier les champs libres. L’application n’ajoute ni le champ matricule, ni la description de révision, ni les identifiants de connexion au PDF. Le nom de fichier proposé est générique. Le document est généré à partir de la révision structurée, sans recopier les métadonnées ni les pièces jointes d’un PDF archivé. Une révision incomplète dépourvue des conditions nécessaires ne peut pas être exportée.

## Premier accès et récupération

1. Choisir **Créer mes dossiers protégés**. Utiliser une phrase de passe unique d’au moins 12 caractères. L’indicateur de longueur et de variété reste une estimation.
2. Conserver la clé de récupération dans un gestionnaire de mots de passe ou sur un support séparé. Il est aussi possible de l’imprimer. La clé suffit pour accéder à vos dossiers. Le fichier texte et l’impression la contiennent en clair. Attention à l’historique du presse-papiers, à sa synchronisation et à la file d’impression.
3. Confirmer la conservation de la clé. Cette étape termine la création du coffre. Aux lancements suivants, cliquer sur **Déverrouiller** avec le mot de passe ou sur **Mot de passe oublié ?** avec la clé et un nouveau mot de passe.

**Si vous perdez les deux secrets, personne ne peut rétablir l’accès à cette copie.** Il n’existe ni compte distant ni mot de passe administrateur.

## Sécurité

- **Verrouiller** ferme la connexion et retire les dossiers de l’écran. La saisie en cours reste chiffrée en mémoire jusqu’au prochain déverrouillage dans la même instance. Une fermeture ou un arrêt du programme fait perdre les modifications non enregistrées.
- Le coffre se verrouille après 15 minutes sans saisie par défaut. **Paramètres de sécurité** permet de choisir 1, 5, 10, 15, 30 ou 60 minutes. Le verrouillage Windows, la déconnexion de la session distante et la mise en veille demandent aussi le verrouillage. Le délai continue de courir pendant le choix d’un fichier ou d’une imprimante. Une boîte Windows peut rester affichée après verrouillage. La fermer avec **Annuler**. Une réponse tardive est ignorée, même après déverrouillage. Les fichiers déjà écrits et les travaux déjà transmis à une imprimante restent à protéger.
- **Modifier le mot de passe** et **Renouveler la clé de récupération** demandent le mot de passe actuel. Après plusieurs essais infructueux, l’interface impose un délai progressif. Ce délai s’applique à l’instance ouverte.
- **Sauvegarder la base de données** produit un fichier chiffré `.clubak` des données enregistrées. Conserver ce fichier sur un autre support, séparément des secrets. Faire une nouvelle sauvegarde après tout changement de mot de passe ou de clé.
- **Restaurer une sauvegarde** est disponible à l’accueil d’une installation vierge et dans le menu **Sécurité** après déverrouillage. Entrer le mot de passe ou la clé en vigueur lors de la sauvegarde. La restauration remplace les dossiers et les accès actuels après vérification. Si un coffre existe, une copie chiffrée de sécurité est créée dans le dossier du coffre avant le remplacement. Il n’y a pas de fusion.
- Les changements d’accès protègent la clé du coffre avec de nouveaux secrets. Ils ne révoquent pas les copies anciennes du fichier d’accès ou des sauvegardes. Protéger ces copies et les retirer quand elles ne sont plus utiles.

## Stockage local

Le dossier `%LOCALAPPDATA%/Carrieres LU Rust/coffre-v1` contient la base chiffrée, le fichier d’accès `acces.json` et le verrou de session. Ne jamais séparer la base du fichier d’accès. Utiliser le format `.clubak` pour transporter les données. Une seule instance à la fois peut ouvrir le coffre.

Les versions antérieures à la 0.2.0 utilisaient `dossiers.sqlite3`. **Aucune migration** n’est effectuée. Les anciennes bases et leurs copies restent en clair à leur emplacement initial. Cette version ne les ouvre pas.

Le format 1 utilise une clé maîtresse aléatoire de 256 bits et deux copies protégées par XChaCha20-Poly1305. La protection par mot de passe repose sur Argon2id (64 Mio, 3 passes, parallélisme 1, sel aléatoire). La clé de récupération est générée indépendamment avec 160 bits aléatoires. HKDF-SHA-256 sépare les clés de base, de brouillon et d’authentification des sauvegardes. La sauvegarde inclut les accès protégés et les données SQLCipher, authentifiés par HMAC-SHA-256.

Le chiffrement protège les données au repos. Il ne garantit pas la confidentialité sur un poste compromis, pendant une session déverrouillée ou dans les copies que Windows peut conserver en mémoire ou sur disque.

## Utilisation des dossiers

1. Dans **Dossier et révisions**, choisir **Nouveau dossier**. Saisir le matricule, le nom, le prénom et la date de naissance. **Enregistrer la personne** contrôle uniquement ces quatre champs et crée la personne.
2. Dans **Situation individuelle**, renseigner la carrière puis cliquer sur **Calculer la carrière**. Seules les dates d’examen et de formation utiles au sous-groupe choisi apparaissent. La période automatique précède les périodes saisies manuellement. Les contrôles de carrière ont lieu lors du calcul. Les messages s’affichent à côté des champs concernés ou sous les cellules de bonification. Modifier un champ efface son message. Le prochain calcul vérifie les corrections.
3. Dans **Carrière**, **Enregistrer** ouvre la même fenêtre que la commande du menu. Créer une révision ou remplacer celle qui est ouverte. La description est facultative. Chaque libellé identifie le numéro, le statut (FON pour les fonctionnaires ou EC pour les employés communaux), le groupe et la date de modification. Les dates de création et de modification sont affichées au format JJ-MM-AAAA. **Annuler** conserve le calcul en cours.
4. **Exporter** enregistre un PDF fixe. **Conditions et hypothèses** et **Bases légales** commencent chacune sur une nouvelle page. Les références sont cliquables. Les polices Helvetica standard utilisent WinAnsi et certains caractères hors de cette gamme sont remplacés.

**Dossiers enregistrés** permet de rechercher une personne par matricule, nom et prénom. La recherche accepte une partie du nom ou du prénom, sans tenir compte des majuscules ni des accents. Par exemple, « agner » trouve « Wagner ». Double-cliquer sur la ligne ou cliquer sur **Ouvrir** pour accéder au dossier. La dernière révision s’ouvre par défaut. La liste en haut de **Situation individuelle** et de **Carrière** permet d’en choisir une autre. Le menu permet de recharger, renommer et supprimer une révision. La numérotation est propre à chaque personne. Les numéros supprimés ne sont pas réutilisés.

## Liens des bases légales

Dans **Paramètres → Bases légales**, chaque adresse correspond à un texte et à tous les articles qui le citent. Seules les adresses HTTPS des domaines `legilux.public.lu`, `data.legilux.public.lu` et `maint.gouvernement.lu` sont acceptées. **Par défaut** rétablit l’adresse d’origine du texte. Cliquer sur **Enregistrer** pour appliquer les changements ou sur **Annuler** pour les abandonner.

Les changements s’appliquent aux liens affichés et aux futurs exports PDF, y compris pour les révisions existantes. Les calculs, les archives et les PDF déjà exportés restent inchangés. Le fichier `%LOCALAPPDATA%/Carrieres LU Rust/bases-legales.json` conserve ces adresses pour le compte Windows, en dehors du coffre et de ses sauvegardes. N’y saisir que des liens publics.

## Affichage

Windows essaie le rendu graphique accéléré FemtoVG. Si le pilote échoue à initialiser la fenêtre, le processus de lancement relance automatiquement l’application avec le rendu logiciel, avant toute interaction. Un processus parent léger attend la fermeture. Aucune relance après un échec en cours d’utilisation. Pour forcer le rendu logiciel sous PowerShell : `$env:SLINT_BACKEND="winit-software"; .\CarrieresLU-Rust.exe`. La liste des dossiers crée seulement les lignes visibles. La recherche automatique est temporisée de 180 ms, et le bouton Recherche reste immédiat. Le moteur de calcul reste inchangé.

## Construction et tests

Depuis la racine, générer les cas de référence avec `python rust-desktop/scripts/oracle.py oracle.json` (dépendances Python openpyxl et reportlab). Définir `CARRIERES_ORACLE` au chemin absolu de oracle.json. Exécuter les commandes suivantes dans `rust-desktop`. La compilation Windows utilise MSVC et Perl pour la construction d’OpenSSL intégré.

- `cargo install cargo-audit --version 0.23.0 --locked` puis `cargo audit --deny unsound`
- `cargo test --locked --lib --test parity -- --nocapture`
- `cargo build --locked --release`
- `carrieres-lu-rust --self-test DOSSIER_DE_RECETTE` (exécutable natif, données fictives)
- `carrieres-lu-rust --headless-test DOSSIER_DE_RECETTE` (rendu logiciel, captures PPM)

GitHub Actions interroge RustSec à chaque construction Windows et chaque lundi sur la branche Rust. Une vulnérabilité connue, un avis de type `unsound` ou l’échec du contrôle bloque la construction. Les avis de fin de maintenance restent visibles et requièrent un suivi. L’audit porte sur les dépendances du fichier Cargo.lock. Il ne garantit pas l’absence de failles.

Le fichier `tests/fixtures/v020.clubak` contient uniquement un dossier fictif produit avec la version 0.2.0. Les tests vérifient son ouverture, une nouvelle révision, la restauration et la récupération. La recette simule les réponses de sélecteurs natifs et le verrouillage Windows. Pour un essai manuel, régler le délai sur une minute, lancer un export PDF et patienter au-delà du délai. Vérifier que le coffre se verrouille, qu’une validation tardive ne produit aucun PDF et que le brouillon revient après déverrouillage. Répéter avec le verrouillage Windows pendant un choix de sauvegarde ou d’imprimante et avec une clé fictive.

Les tests comparent les résultats structurés et les fiches de tous les sous-groupes aux résultats Python (oracle 0.3), testent la validation et la persistance, puis vérifient les sauts de page et les liens PDF avec pypdf. La parité visuelle, les interactions humaines et les données de l'utilisateur restent à valider avant diffusion.

Interface réalisée avec [Slint](https://slint.dev/) 1.19.1. Vérifier les conditions de licence de Slint et des autres dépendances avant toute distribution publique.

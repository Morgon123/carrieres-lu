# Carrières LU Desktop — prototype portable 0.3

Version expérimentale fondée sur le moteur de Carrières LU Web 0.2.
Simulation, formation et test uniquement. Règles au 1er août 2026.
Aucune décision administrative ni validation juridique individuelle.

## Démarrer

Windows x86-64 : extraire intégralement le dossier, ouvrir CarrieresLU.exe.
Linux x86-64 : extraire intégralement le dossier et lancer ./CarrieresLU.
Les bibliothèques et les fichiers de _internal doivent rester avec l'exécutable.
Python n'est pas nécessaire. Linux nécessite une distribution glibc et les
bibliothèques graphiques système compatibles. Ne pas exécuter depuis l'archive.

Le programme ne nécessite pas de connexion internet pour les calculs et exports.
Enregistrement explicite des dossiers dans une base SQLite locale non chiffrée, dans le répertoire de données de l'utilisateur (hors dossier portable). Matricule obligatoire de 13 chiffres, nom et prénom obligatoires ; la recherche accepte les trois champs. Les révisions et leurs exports sont conservés sans recalcul automatique. N'utiliser que des identifiants fictifs. Aucun dossier n'est enregistré automatiquement. Dates de saisie : JJ-MM-AAAA (01012020 est converti en 01-01-2020). La période automatique de service provisoire/d'initiation apparaît avant calcul. Le PDF ne contient pas de champs de nom ou d'employeur modifiables. Le bouton Nouveau dossier
efface les champs en mémoire, pas les documents déjà exportés. N'utiliser
que des dossiers fictifs pendant les essais. Les PDF et Excel sont enregistrés
uniquement à la demande, à l'emplacement choisi.

## Statut et limites

Prototype de test, non signé. Pas d'édition manuelle des lignes, d'édition des
règles, de calendrier historique, de mise à jour automatique ou de télémétrie.
Ne pas confondre les tests automatisés Qt hors écran avec une validation graphique
sur toutes les distributions et configurations. Aucun usage administratif réel
n'est validé. Les références légales et le programme sont fournis sans garantie
de mise à jour automatique ; vérifier les textes et les résultats.

## Composition et licences

BUILD.json identifie le commit, les versions Python et dépendances et les hashes
des CSV. LICENSES contient les notices de distributions retrouvées lors de la
construction. Qt/PySide et Shiboken sont distribués sous leurs licences
applicables (notamment LGPLv3/GPLv3 ou licence commerciale selon composants).
Le paquet conserve les bibliothèques dynamiques séparées, sans UPX.
Le code source du prototype et les scripts de construction sont disponibles :
https://github.com/Morgon123/carrieres-lu/tree/experiment/desktop-qt

Les notices collectées automatiquement ne constituent pas une revue exhaustive
des licences des composants natifs. Avant redistribution à des tiers,
vérifier les droits et obligations de chaque composant, fournir les notices,
textes de licence et sources correspondantes selon les conditions applicables,
et préserver les droits de modification/remplacement des bibliothèques.
Aucune licence du code propre au projet n'est ajoutée par ce paquet.

Ne pas publier ce prototype comme version finale. Les artefacts CI sont destinés
à l'exploitant pour validation technique, et ne contiennent pas de dossier réel.

Depuis 0.3 : enregistrer d'abord la personne (matricule, nom, prénom et date de naissance), puis calculer et enregistrer une carrière. Les révisions R1, R2… sont propres à chaque personne. La migration du schéma 1 vers 2 crée une sauvegarde locale *.avant-v2-*.bak ; elle contient les mêmes données personnelles non chiffrées. Fermer les anciennes instances avant mise à jour. Pour revenir à une ancienne version, restaurer une copie de la sauvegarde, sans écraser la base v2 ; les données créées après migration ne seront pas dans cette sauvegarde.

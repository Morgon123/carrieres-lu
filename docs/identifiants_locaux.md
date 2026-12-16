# Identifiants exclusivement locaux — 16.12.2026

Décision du propriétaire : maintenir le moteur Python sur Railway et traiter
le nom et les employeurs uniquement dans le navigateur. Projet indépendant
de simulation/formation/test, non destiné à des dossiers tiers identifiables.

## Architecture

- Les champs locaux n'ont aucun attribut name et restent désactivés sans JS.
- Le navigateur POST uniquement une liste fermée de paramètres de carrière.
- Le serveur refuse explicitement les champs nom/employeur non vides (422),
  accepte les anciens champs vides pour les clients de test et crée ses propres
  libellés Simulation sans nom / Période N. Une requête fabriquée hors interface
  peut toujours parvenir à l'infrastructure ; le refus ne signifie pas que les
  octets n'ont jamais été reçus par Railway.
- Les calculs et corrections utilisent fetch de même origine ; les identifiants
  restent dans le DOM et la mémoire JS, sans cookies, localStorage,
  sessionStorage, URL, journal ou appel externe. L'index de période (issu de
  l'ordre de saisie) reste associé aux dates lors du tri chronologique.
- Les exports serveur sont des modèles génériques ; le navigateur les
  personnalise avant de déclencher un téléchargement local par URL Blob.
  Les champs AcroForm nom et employeur_N restent modifiables dans le PDF.
  Les cellules XLSX sont mises à jour en texte inline, sans formule.
- L'export correspond au dernier calcul, même si le formulaire a depuis été
  modifié. Recalculer après modification ; un bouton efface les identifiants
  de la page et du dernier résultat. Pas d'effacement des fichiers téléchargés
  ou de la mémoire que le navigateur/OS gère lui-même.
- Sans JS : calcul et exports génériques. Si la personnalisation échoue, pas
  de téléchargement partiellement personnalisé ni de repli qui envoie les
  identifiants ; message explicite. PDF : polices standard et espace limité ;
  certains caractères ou libellés longs exigent un nom abrégé ou une saisie
  manuelle dans un lecteur PDF compatible après export générique.

## Dépendances navigateur

pdf-lib 1.17.1 (MIT) et fflate 0.8.4 (MIT). Les bundles UMD sont téléchargés
**uniquement à la construction**, à partir des archives npm dont les SHA-512
sont épinglés dans scripts/preparer_exports_locaux.py. Aucune exécution de
script npm ; seuls les fichiers attendus et les licences sont copiés.
Les empreintes ont été relevées par le CI 49746419745 ; pdf-lib correspond
également à l'empreinte publiée dans des lockfiles publics. Les bundles sont
servis par Carrières LU lui-même, sous CSP self, sans CDN dans le navigateur.

Le code client traite exclusivement les documents générés par le serveur,
pas des fichiers fournis par des utilisateurs. La taille des documents est
bornée côté client ; cette mesure ne remplace pas l'évaluation des parseurs.
Les bibliothèques et leurs composants embarqués doivent faire l'objet d'une
revue de sécurité et de licence avant publication. Le fait que les versions
soient épinglées ne démontre ni l'absence de vulnérabilité ni l'intégrité de
leur chaîne de construction upstream. Ne pas renouveler automatiquement
leurs empreintes.

Pour un lancement Python local (hors Docker), exécuter au préalable
`python scripts/preparer_exports_locaux.py` ; les calculs anonymes restent
possibles en l'absence de ces bundles.

## Validation

Tests serveur : refus de champs identifiants directs sur les trois routes,
exports génériques, champs éditables et ordre chronologique, cas métier.
Tests Chromium : interception de tous les POST, vérification des marqueurs
dans les téléchargements mais pas dans les requêtes/réponses serveur ;
corrections de validation, ordre inversé, données littérales et formules
Excel, effacement local, secours sans JavaScript.

Cette branche feature/local-identifiers est séparée de la branche Railway
de développement pendant les vérifications. Le verrou public reste fermé.
Les dates et paramètres nécessaires peuvent toujours identifier indirectement
une personne ; la notice et l'analyse RGPD demeurent à finaliser.

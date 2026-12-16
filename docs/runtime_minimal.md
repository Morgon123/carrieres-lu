# Comparaison des runtimes minimaux — 16.12.2026

Expérience isolée à partir de fb469e5 (branche phase-1-public-security). Le Dockerfile déployé n'est pas modifié ; aucune image publiée ni modification Railway. Workflow : [49749825891](https://github.com/Morgon123/carrieres-lu/actions/runs/49749825891).

## Méthode

Deux candidates sont construites à partir d'images de base résolues par digest à la date de l'essai :
- Python 3.12.16 sur Alpine 3.25 : mise à jour apk et construction multi-étapes ; dépendances binaires uniquement.
- Google Distroless Debian 13 nonroot : construction Python 3.13 Slim Trixie compatible ABI, dépendances binaires uniquement ; copie du code et des bibliothèques nécessaires dans le runtime sans shell ni gestionnaire de paquets.

Les dépendances Python et les archives JavaScript épinglées restent identiques. Les métadonnées des paquets OS et Python sont conservées. Même lanceur Linux et limites applicatives, même refus par défaut. Le test HTTP privé et les tests Chromium (sur le conteneur candidat en mode local accessible uniquement sur boucle locale du runner) incluent calculs, exports personnalisés, absence d'identifiants dans les POST, correction des erreurs, chemin sans JS et saturation. Restrictions Docker : 256 Mio, 1 CPU, lecture seule, tmpfs limité, toutes les capabilities supprimées, 64 PID et no-new-privileges. Le scanner Trivy et le seuil HIGH/CRITICAL restent inchangés.

## Critères de promotion

Un nombre inférieur de CVE ne suffit pas : comparer les vulnérabilités distinctes et leur gravité/exposition, la disponibilité des correctifs et les limites de détection du scanner selon la distribution. Ne pas adopter une candidate dont le scan strict échoue sans analyse et décision explicite. Avant toute promotion :
- figer les digests retenus et vérifier la provenance/signature lorsqu'elle est disponible ;
- vérifier l'intégralité des tests Python sous le runtime retenu, pas seulement les parcours HTTP et Chromium ;
- vérifier l'absence de fichiers setuid/setgid et le maintien des protections, y compris sans les options Docker de test ; conserver les métadonnées nécessaires au scan ;
- valider la compatibilité Railway en privé, les métriques et le retour arrière ; ne pas supposer que les options Docker restreintes sont disponibles chez l'hébergeur.

Références : [image Python officielle](https://hub.docker.com/_/python), [Distroless](https://github.com/GoogleContainerTools/distroless), [compatibilité ABI Python](https://github.com/GoogleContainerTools/distroless/blob/main/python3/README.md).

## Résultats provisoires

Référence Debian Trixie Slim : 106 tests réussis, audit Python et npm réussis ; 49 occurrences HIGH, zéro CRITICAL (audit 49749134178). RAM du conteneur restreint précédent : 54,25 Mio après essai.

Distroless : build, protections, refus par défaut, HTTP, Chromium et exports personnalisés réussis. Image inspectée : 41 280 894 octets ; Python Debian 3.13.5 ; RAM après essai 56,53 Mio. Trivy : 35 occurrences HIGH, zéro CRITICAL, notamment Python et Expat ; échec strict. Ne pas retenir en l'état. Digest du constructeur : python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 ; runtime : gcr.io/distroless/python3-debian13@sha256:ea9e345788506e3b546f48ac256f461ab4c98bd08360878ae27fb1ec500304f0.

Alpine : build, protections, refus par défaut, HTTP et Chromium réussis ; résultat du scanner à relever.

Toutes les mesures RAM sont des instantanés après test, pas des pics ni des mesures Railway. Le verrou public demeure fermé.

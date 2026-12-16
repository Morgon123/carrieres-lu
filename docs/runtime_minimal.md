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

## Résultats de l'expérience initiale

Référence Debian Trixie Slim : 106 tests réussis, audit Python et npm réussis ; 49 occurrences HIGH, zéro CRITICAL (audit 49749134178). RAM du conteneur restreint précédent : 54,25 Mio après essai.

Distroless : build, protections, refus par défaut, HTTP, Chromium et exports personnalisés réussis. Image inspectée : 41 280 894 octets ; Python Debian 3.13.5 ; RAM après essai 56,53 Mio. Trivy : 35 occurrences HIGH, zéro CRITICAL, notamment Python et Expat ; échec strict. Ne pas retenir en l'état. Digest du constructeur : python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 ; runtime : gcr.io/distroless/python3-debian13@sha256:ea9e345788506e3b546f48ac256f461ab4c98bd08360878ae27fb1ec500304f0.

Alpine : build, protections, refus par défaut, HTTP et Chromium réussis ; audit strict réussi (0 HIGH, 0 CRITICAL détectés). Image inspectée : 38 113 530 octets ; Python 3.12.16 ; RAM après essai 50,84 Mio. Digest : python@sha256:7e8fa302a22b218fe786f6ec9eb7c04398282d58c6b95cc43147aad869d295b5. Trivy détecte Alpine 3.25.0, 38 paquets OS et les métadonnées Python, mais affiche un avertissement « This OS version is not on the EOL list ». La [documentation de couverture Trivy](https://trivy.dev/docs/latest/guide/coverage/os/) consultée ne liste explicitement que jusqu'à 3.22. La [branche Alpine 3.25](https://alpinelinux.org/releases/) est officielle et maintenue ; sa [base secdb](https://secdb.alpinelinux.org/v3.25/) dispose de données main/community actualisées le 15.12.2026. La version 3.25.1 a été publiée le 15.12.2026. Il faut vérifier la couverture effective du scanner et les avis officiels sur l'inventaire exact, ainsi que l'état des correctifs de l'interpréteur Python et des composants natifs intégrés dans les wheels. Un résultat nul n'est pas une preuve d'absence de vulnérabilité.

**Décision provisoire : Alpine est la candidate préférée**, conservant Python 3.12 et les fonctionnalités. Pas de promotion immédiate : vérifier les avis indépendamment, tous les tests Python dans l'environnement musl, les privilèges du runtime sans restrictions supplémentaires et les digests. Distroless est rejeté en l'état. Aucune modification du Dockerfile déployé.

Toutes les mesures RAM sont des instantanés après test, pas des pics ni des mesures Railway. Le verrou public demeure fermé.

## Validation complémentaire et décision du 16.12.2026

Commit candidat testé : `1bdd506bd98fdc1de70ea464f4bc05d880ba79b5`. Le Dockerfile épingle le digest Alpine retenu, exécute apk upgrade dans la base puis construit et copie les dépendances binaires et les bundles locaux. Les métadonnées APK/Python sont conservées. Les mises à jour apk et les résolutions des wheels ne sont pas entièrement reproductibles à long terme ; le digest de base ne fige pas ces entrées.

- [Tests 49753709525](https://github.com/Morgon123/carrieres-lu/actions/runs/49753709525) : 106 tests Python réussis sur le runner, Chromium réussi, conteneur standard et restreint réussis, refus du lancement root et de la configuration vide réussis, aucun fichier setuid/setgid détecté, no_new_privs=1 et CapEff=0. Les 106 tests ont également réussi dans une image de test dérivée du runtime exact, non-root, hors réseau, avec dépendances de test isolées. Les dépendances de test ne font pas partie de l'image de production.
- [Audit 49753709532](https://github.com/Morgon123/carrieres-lu/actions/runs/49753709532) : Python, graphe npm déclaré et Trivy HIGH/CRITICAL réussis. L'avertissement de couverture Alpine 3.25 demeure. L'inventaire APK confirme Alpine 3.25.1 (Trivy identifie 3.25.0 dans son rapport), 38 paquets installés, dont 22 ont un historique de correctifs dans les flux officiels. Le contrôle `scripts/verifier_secdb_alpine.py` a comparé 211 versions de correction par `apk version -t` et signalé zéro correctif publié manquant. Les 16 autres paquets n'ont pas d'historique dans ces flux ; aucune conclusion de sécurité n'en est déduite. Les flux sont identifiés par date et SHA-256 dans les journaux CI.
- Mesures CI : image inspectée 39 035 483 octets ; RAM après essai 50,69 Mio (standard et restreint), 1 export sur 4 simultanés accepté puis service disponible. Ni un pic mémoire ni une mesure Railway.

### Avis résiduels hors du résultat nul du scanner

Le [tracker officiel Alpine 3.25-main](https://security.alpinelinux.org/branch/3.25-main), consulté le 16.12.2026, signale trois avis de gravité NVD inconnue sur BusyBox 1.38.0-r9 ([CVE-2026-38753](https://security.alpinelinux.org/vuln/CVE-2026-38753), [38754](https://security.alpinelinux.org/vuln/CVE-2026-38754), [38755](https://security.alpinelinux.org/vuln/CVE-2026-38755)) et [CVE-2026-119586](https://security.alpinelinux.org/vuln/CVE-2026-119586) sur la famille SQLite. Le premier groupe concerne des entrées traitées par awk et ash, dont aucun parcours applicatif n'exécute des scripts fournis par l'utilisateur. L'avis SQLite concerne l'outil de récupération en ligne de commande ; l'inventaire ne contient que sqlite-libs 3.54.1-r1, pas le paquet sqlite. Le service ne reçoit pas de bases de données. Ces observations réduisent l'exposition apparente, ne prouvent pas l'inexploitabilité et ne valent pas dérogation.

Inventaire natif : Python 3.12.16, OpenSSL 3.5.10, SQLite 3.54.1, zlib 1.4, Expat 2.9.0 et Pillow 13.0.0 (FreeType 2.14.3, LittleCMS 2.19, WebP 1.6.0, AVIF 1.4.2, libjpeg-turbo 3.2.0, zlib-ng 2.3.3, JPEG 2000 2.5.4, libtiff 4.7.2). L'inventaire révèle notamment Expat 2.9.0 embarqué dans Python, non enregistré comme APK. Les [notes Python 3.12](https://docs.python.org/3.12/whatsnew/changelog.html) mentionnent une mise à jour Expat 2.10.0 pour les CVE-2026-113351, 115506, 117610 et 118370 ; l'avis [CVE-2026-137992](https://access.redhat.com/security/cve/cve-2026-137992) nécessite également vérification. La version officielle [Python 3.12.16](https://www.python.org/downloads/release/python-31216/) embarque 2.9.0 ; ne pas supposer que la mise à jour apk corrige cette copie. L'application n'accepte pas de fichiers XML importés ni de documents d'utilisateur, ce qui réduit la surface directe, mais la revue des composants natifs et les correctifs demeurent nécessaires avant ouverture. L'inventaire Pillow ne constitue pas un SBOM complet ni un audit de ses bibliothèques incorporées.

**Décision : promotion d'Alpine uniquement pour les essais privés Railway, avec données fictives.** Aucun changement de règles statutaires ou de code applicatif. Ne pas lever le verrou public. Le commit Debian précédent de phase-1-public-security est `fb469e5a7b66a4379995c2e0cdc2d933cca75615` ; conserver son déploiement Railway pour retour arrière. Les expérimentations antérieures Bookworm/Distroless restent documentées ; le workflow historique de substitution du premier FROM doit être adapté avant toute réexécution sur le Dockerfile multi-étapes. Le contrôle SecDB complète, mais ne remplace pas, Trivy et les avis upstream. La validation réelle Railway et les risques natifs résiduels restent ouverts.

## Validation Railway

Le 16.12.2026, le propriétaire a confirmé les six contrôles fonctionnels du déploiement privé Alpine (déploiement, authentification, calcul, PDF, Excel et production inchangée). Cela ne remplace pas les mesures de charge ou le test de confiance du proxy. Les tests et audits après promotion sont réussis (49754258086 et 49754257943). Le verrou public reste fermé.

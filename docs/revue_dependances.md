# Revue des dépendances — 16.12.2026

Périmètre : build fonctionnel 57a094a, audit GitHub Actions [49748067480](https://github.com/Morgon123/carrieres-lu/actions/runs/49748067480). Python : audit réussi. Debian : 49 occurrences HIGH, zéro CRITICAL, 13 identifiants CVE distincts (plusieurs paquets binaires peuvent partager un paquet source). Aucun résultat supprimé ou ignoré.

## Debian Trixie

Les descriptions ci-dessous proviennent du Debian Security Tracker consulté le 16.12.2026. L'analyse de l'exposition est préliminaire : absence de chemin applicatif identifié n'est pas preuve d'inexploitabilité, notamment en cas de compromission préalable. L'ensemble des paquets reste soumis à l'audit strict.

| Source | CVE (avis Debian) | Surface décrite et exposition dans Carrières LU |
|---|---|---|
| util-linux | [76642](https://security-tracker.debian.org/tracker/CVE-2026-76642), [78408](https://security-tracker.debian.org/tracker/CVE-2026-78408), [78409](https://security-tracker.debian.org/tracker/CVE-2026-78409), [78410](https://security-tracker.debian.org/tracker/CVE-2026-78410) (2026) | Opérations de montage privilégié et gestion des namespaces/cgroups. Aucun montage demandé par l'application ; exécution non-root, bits setuid/setgid supprimés, no_new_privs. Prérequis d'exploitation à vérifier dans le conteneur réel. |
| dpkg | [2026-91094](https://security-tracker.debian.org/tracker/CVE-2026-91094) | Extraction de paquets source malveillants. Le service ne reçoit ni n'extrait de paquets Debian ; les mises à jour apt ont lieu à la construction. |
| acl | [2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369) | Opérations ACL privilégiées sur chemins manipulables. Pas de gestion ACL pilotée par formulaire ; application non-root. |
| ncurses | [2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) | Dépassement de tampon dans l'utilitaire infocmp. Pas de fonction terminal/infocmp exposée par le service. |
| sqlite3 | [119373](https://security-tracker.debian.org/tracker/CVE-2026-119373), [119374](https://security-tracker.debian.org/tracker/CVE-2026-119374), [119379](https://security-tracker.debian.org/tracker/CVE-2026-119379), [119586](https://security-tracker.debian.org/tracker/CVE-2026-119586) (2026) | FTS5, application de changesets, récupération par shell SQLite. Pas de base de données, de SQL utilisateur, ni d'import de fichiers dans l'application. La bibliothèque peut toutefois être présente dans l'environnement Python. |
| systemd | [2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742) | Élévation locale liée à systemd-homed. Le lanceur du conteneur exécute Uvicorn, pas systemd-homed. |
| perl | [2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538) | Épuisement mémoire lors de la lecture d'archives avec Archive::Tar. Aucun import d'archive utilisateur ni traitement Perl dans les parcours applicatifs. |

Les versions Trixie concernées restent signalées par le dernier scan ; les correctifs disponibles dans d'autres distributions ne justifient pas de mélanger leurs dépôts avec Trixie. Les protections non-root et les limites Docker réduisent certains risques mais ne corrigent pas les CVE. Prochaine mesure : évaluer une image d'exécution minimale sur une branche expérimentale, sans supprimer les métadonnées nécessaires au scanner. Si aucune image satisfaisante, documenter les risques résiduels et demander une revue/validation explicite avant toute exception. Le scanner ne doit pas être contourné.

## JavaScript

- pdf-lib 1.17.1 : [Snyk](https://security.snyk.io/package/npm/pdf-lib) ne répertorie pas de vulnérabilité directe connue à la date de consultation. Cela ne couvre pas nécessairement les composants intégrés. Le paquet déclare @pdf-lib/standard-fonts, @pdf-lib/upng, pako et tslib. Les versions 1.0.0, 1.0.1, 1.0.11 et 1.14.1 respectivement sont une résolution observée, non un SBOM attesté du bundle distribué. Identifier les versions réellement incorporées, vérifier leurs licences et avis ; ne pas assimiler un audit npm du graphe résolu à un audit du bundle.
- fflate 0.8.4 : la version retenue est postérieure aux correctifs de [CVE-2026-45820](https://github.com/advisories/GHSA-px8p-9vwx-vf98) (0.8.3 pour la branche 0.8) et de [CVE-2026-142183](https://www.vulncheck.com/advisories/fflate-through-0.8.3-denial-of-service-via-zip64-central-directory-entry-count) (0.8.4). Aucun avis direct actif recensé par [Snyk](https://security.snyk.io/package/npm/fflate/0.8.4) au moment du contrôle.
- Ces bibliothèques traitent des documents issus du serveur, pas des fichiers importés par les utilisateurs. Les archives d'installation sont épinglées SHA-512 ; les bundles sont servis localement. Cela réduit les risques d'entrée et de dépendance externe à l'exécution, sans garantir l'absence de vulnérabilité.
- Un audit npm complémentaire du graphe déclaré est préparé dans le workflow de sécurité ; il ne remplace ni l'identification des composants incorporés ni la revue de leurs licences.

## Décision

Validation fonctionnelle privée uniquement. Aucun avis de sécurité levé, aucune autorisation de publication. Les essais réels Railway de proxy et de charge et la notice définitive restent requis. Toute mise à jour des bibliothèques doit repasser les tests navigateur, PDF/XLSX et conteneur.

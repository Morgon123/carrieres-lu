# Validation de Python 3.14 sur Alpine — 16.12.2026

## Première candidate

Commit 7de6ac8 ; base Python 3.14.11 Alpine 3.25, digest résolu par le CI : sha256:d7ffdb684990c390c2d3c08cbafabc1083317c7ceb441fb85766e511a0825e72.

- [Tests 49755085209](https://github.com/Morgon123/carrieres-lu/actions/runs/49755085209) : 106 tests sur le runner et 106 dans le runtime Alpine 3.14 ; tests Chromium, HTTP, protections, refus root/configuration vide et saturation réussis. Image 38 485 077 octets, RAM après test restreint 56,68 Mio. Inventaire natif : Python 3.14.11, Expat 2.11.0, OpenSSL 3.5.10, SQLite 3.54.1, zlib 1.4, Pillow 13.0.0 et composants embarqués inchangés par rapport à la candidate précédente.
- [Audit 49755085219](https://github.com/Morgon123/carrieres-lu/actions/runs/49755085219) : Python et npm réussis ; SecDB : 30 paquets APK, 18 avec historique, 200 comparaisons, aucun correctif publié manquant. Trivy : 1 HIGH et 0 CRITICAL, setuptools 70.3.0, [CVE-2025-47273](https://github.com/pypa/setuptools/security/advisories/GHSA-5rjg-fvgr-3xxf), corrigé à partir de 78.1.1.

## Deuxième candidate : runtime sans outils de packaging

Le signalement est compatible avec les [observations sur le SBOM interne de pip](https://github.com/aquasecurity/trivy/discussions/11259), qui répertorie du code provenant de setuptools 70.3.0. Cela ne démontre pas à lui seul que le signalement est un faux positif dans notre image. Le build imprime les entrées pertinentes du vendor.txt avant désinstallation. Aucun traitement de données utilisateur ne nécessite pip, setuptools ou ensurepip.

Le Dockerfile épingle désormais le digest testé, désinstalle effectivement pip et setuptools s'ils sont présents et retire le module ensurepip avec ses archives d'amorçage du système de fichiers final. Il ne supprime pas sélectivement les métadonnées des composants conservés et ne modifie aucun seuil ou exclusion du scanner. Le constructeur conserve les outils nécessaires à l'installation de wheels. Les dépendances de test sont préparées dans une image de construction puis seules les dépendances de test sont copiées vers une image dérivée du runtime exact ; elles ne sont pas incluses dans l'image déployable. Le CI vérifie aussi l'absence des modules pip, setuptools, pkg_resources, ensurepip et la protection en écriture de /opt/site.

Commit de code et CI candidat : 402842b. Les nouveaux tests et audits doivent être validés avant intégration à la branche de préproduction. Les constats du premier essai ne prouvent pas la réussite de la seconde candidate.

## Décision de publication

La branche phase-1-public-security reste sur Alpine/Python 3.12.16 déjà validée fonctionnellement sur Railway. La branche expérimentale ne sera pas déployée sans validation. Les avis BusyBox/SQLite, l'inventaire et les avis des bibliothèques natives (dont Pillow), la couverture du scanner Alpine, les composants des bundles JS et les conditions réelles Railway demeurent des points de revue. Pas de modification des règles de calcul, de main ou release/0.1, ni d'ouverture publique.

## Validation finale et promotion privée

Le [CI 49755671446](https://github.com/Morgon123/carrieres-lu/actions/runs/49755671446) du commit 402842b a réussi : 106 tests sur le runner et 106 dans le runtime Alpine 3.14 sans pip, Chromium, tests HTTP standard/restreint, refus root/configuration vide et protection de /opt/site. Inventaire confirmé : Python 3.14.11, Expat 2.11.0, absence des modules pip, setuptools, pkg_resources et ensurepip. Image : 38 486 130 octets ; RAM après essai restreint : 56,6 Mio ; un export sur quatre simultanés accepté puis service disponible. Mesure ponctuelle CI, pas une mesure de pic ou Railway.

L'[audit 49755671476](https://github.com/Morgon123/carrieres-lu/actions/runs/49755671476) est réussi : Python, npm, Trivy HIGH/CRITICAL sans exclusions, SecDB (200 comparaisons, aucun correctif publié manquant). Le build confirme que setuptools 70.3.0 est référencé dans vendor.txt de pip ; setuptools autonome absent ; pip 26.3 désinstallé. Le résultat nul ne vaut pas audit complet des bibliothèques incorporées ni absence de vulnérabilité. Avertissement de couverture Alpine 3.25, avis BusyBox/SQLite, composants natifs et bundles JS restent documentés à examiner avant publication.

Décision : promouvoir le runtime Python 3.14 sur phase-1-public-security uniquement, pour validation fonctionnelle privée Railway avec données fictives. Commit antérieur de retour arrière : b8d0770735a9fd655b8fe4303af645e69d7cb829 (Alpine/Python 3.12 validé sur Railway). Aucune modification du moteur, de main ou release/0.1. Le verrou public reste fermé. Avant publication, valider le déploiement, la charge réelle, le proxy, les risques résiduels et la notice. Ne pas activer les quotas clients avant les essais documentés.

## Validation fonctionnelle Railway

Le 16.12.2026, après promotion du commit 5e49b7c, le propriétaire a indiqué que tout semblait fonctionner dans la version de développement. Les [tests 49756115617](https://github.com/Morgon123/carrieres-lu/actions/runs/49756115617) et l'[audit 49756115424](https://github.com/Morgon123/carrieres-lu/actions/runs/49756115424) du commit promu sont réussis. Il s'agit d'une confirmation fonctionnelle, pas d'une validation des métriques, de la chaîne proxy, des journaux ou de la publication.

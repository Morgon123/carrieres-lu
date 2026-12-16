# Carrières LU

**Version 0.2 — référence stable pour la préparation d'une bêta fermée (16 décembre 2026).** Branche [release/0.2](https://github.com/Morgon123/carrieres-lu/tree/release/0.2), code testé au commit `7905f0b1c3bf9f9ce12521267b8e68a9210e1985`. Ne pas modifier cette branche après le gel ; toute correction doit être développée et testée séparément. La version historique [release/0.1](https://github.com/Morgon123/carrieres-lu/tree/release/0.1) et main restent inchangés. Le verrou de publication publique est fermé. Le gel du code n'autorise pas à lui seul l'envoi d'invitations : voir les contrôles du [plan de bêta fermée](docs/beta_fermee.md).

## Notes de version 0.2

- Moteur statutaire de la version 0.1 conservé ; règles au 01.08.2026, indépendamment des dates saisies.
- Noms et employeurs facultatifs conservés dans le navigateur ; exports génériques produits en mémoire, personnalisation PDF/Excel locale, champs PDF modifiables. Secours sans JavaScript sans identifiants.
- Protection des formulaires et des exports, accès privé par authentification HTTP Basic, limites globales de ressources et de requêtes, refus par défaut ; quota par client préparé mais désactivé tant que le proxy n'est pas validé.
- Runtime Alpine 3.25 / Python 3.14.11, Expat 2.11.0, utilisateur non-root, outils de packaging Python absents du runtime, image de base épinglée.
- Avertissement non officiel, conditions d'utilisation françaises, information de confidentialité provisoire et modèle de notice publique configurable, sans coordonnées réelles dans Git.
- Tests et audit du code gelé : [109 tests et Chromium, conteneurs standard et restreint](https://github.com/Morgon123/carrieres-lu/actions/runs/49761171335), [Python, npm, Trivy et SecDB](https://github.com/Morgon123/carrieres-lu/actions/runs/49761171572). Résultat Trivy 0 HIGH / 0 CRITICAL ; SecDB : 200 comparaisons, aucun correctif publié manquant détecté. Image 38 489 466 octets, RAM après test restreint 56,9 Mio (instantané CI, ni pic ni mesure Railway).

### Limites et statut

Ce gel est une référence de code pour tests privés, pas une certification de sécurité ou de conformité ni une validation métier exhaustive. L'ultime essai fonctionnel Railway de la notice configurable, les mesures réelles de charge, les vérifications des journaux, les risques résiduels (BusyBox/SQLite, composants natifs et bundles JS, couverture Alpine 3.25), l'information des testeurs et les garanties d'hébergement demeurent à vérifier avant invitations. La validation du proxy et la notice publique définitive restent nécessaires avant toute ouverture publique. Railway Hobby est retenu provisoirement ; le choix de l'hébergeur et du domaine définitifs est reporté. Le code est figé, mais les reconstructions de l'image peuvent différer (mises à jour APK et résolution des wheels) ; refaire les audits lors d'un redéploiement et conserver si possible le déploiement/image effectivement validé.

Application web d’établissement et de simulation des carrières des fonctionnaires et employés communaux au Luxembourg.

## Objectif
Produire une chronologie explicable des grades, échelons et points indiciaires à partir de données individuelles et de règles statutaires, avec exports Excel et PDF.

## Périmètre de la première version (validé le 14 décembre 2026)
La première version couvre les fonctionnaires communaux et les employés communaux relevant des régimes actuels. Les fonctionnaires de l'État, le groupe D1 des employés, les anciens régimes et les dispositions transitoires sont exclus. La simulation couvre une carrière sans interruption, jusqu'au dernier échelon du dernier grade accessible sans limite d'âge. La durée normale du service provisoire est sélectionnable (24 ou 36 mois); la période d'initiation des employés est fixée à 24 mois, avec réduction possible. Le supplément personnel à 55 ans est simulé selon les règles distinctes des deux statuts (art. 35 du RGD employés; interprétations particulières à confirmer); les autres accessoires sont exclus. Les simulations appliquent les règles du 01.08.2026 quelle que soit la date saisie, conformément à l'avertissement de l'application. Prototype non officiel à des fins pédagogiques et de test. Le moteur et l'interface web sont implémentés. Trois fiches B1 de référence concordent intégralement pour le traitement de base; la validation métier des autres groupes reste à compléter. Le rapprochement documentaire avec le RGD des fonctionnaires consolidé au 01.08.2026 est réalisé, avec réserves et textes complémentaires à consulter (voir la documentation des bases légales).

## Architecture proposée
- Python, FastAPI, Jinja2, JavaScript natif, unittest; openpyxl et ReportLab pour les exports.
- Données statutaires CSV UTF-8 séparées par des points-virgules.
- Moteur de calcul événementiel indépendant de l'interface et de l'export.
- Règles datées et référencées; distinction entre droits acquis, décisions et projections.
- Pas de stockage permanent des données personnelles par défaut.

## Exécution du moteur (prototype)
Le moteur seul ne nécessite pas de dépendance externe. Le CI exécute la suite sur Python 3.12 et dans le runtime Alpine/Python 3.14.11.

```bash
python -m unittest discover -s tests -v
python -m examples.demo
```

Le moteur est accessible via `app.engine.calcul.calculer(Dossier(...))`. La computation fictive et le développement de carrière sont distincts dans le moteur, mais réunis dans un seul tableau de la fiche de traitement, sans ligne de nomination provisoire et avec les colonnes Date et Échéance. L'export Excel est disponible depuis la fiche de traitement. Il reprend le résultat affiché et les hypothèses, sans conserver de fichier sur le serveur. Le supplément à 55 ans est le seul accessoire inclus. Résultat CI de la version 0.2 : [109 tests réussis](https://github.com/Morgon123/carrieres-lu/actions/runs/49761171335).

## Bases légales dans les fiches

La rubrique repliable « Bases légales » de l'interface et les sections Conditions des exports PDF et Excel utilisent un même sélecteur (`app/bases_legales.py`). Les articles sont issus des deux catalogues CSV `data/references_legales.csv` et `data/regles_references.csv`, filtrés par statut et carrière, transitions effectivement parcourues ou première transition bloquée, et grades atteints pour les allongements. Les articles d'un même texte sont regroupés par rubrique, avec liens vers les sources du catalogue. Les références hors périmètre, obsolètes ou à revoir ne sont pas présentées comme des règles appliquées. Les notes distinguent notamment les conventions de report et de classement, l'assimilation des avancements en échelon des employés (base précise à confirmer), et l'absence de contrôle de l'admissibilité de la réduction de stage. L'art. 2 du RGD du 14.08.2017 vise le changement de groupe durant le stage et n'est donc pas cité comme base de la réduction ordinaire saisie manuellement. Les liens ne constituent pas une certification de validité ni un contrôle individuel des conditions. Aucun changement de comportement du moteur.

## Lancer l'interface web en local

Depuis la racine du dépôt, avec Python 3.12 (versions des dépendances verrouillées et testées sous Linux) :

```bash
python -m venv .venv
```

Sous Windows PowerShell, sans activation obligatoire :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/preparer_exports_locaux.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Sous Linux/macOS :

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/preparer_exports_locaux.py
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Ouvrir http://127.0.0.1:8000. Pour les tests de l'interface, installer requirements-dev.txt avant d'exécuter unittest. L'interface utilise FastAPI, Jinja2 et JavaScript natif (pas de CDN). Le prototype ne conserve aucun dossier. Les noms et employeurs facultatifs restent dans le navigateur ; les modèles PDF/XLSX génériques sont générés en mémoire sur le serveur et personnalisés localement. Les deux bundles JavaScript sont servis localement et préparés à partir d'archives npm épinglées SHA-512. Voir [identifiants locaux](docs/identifiants_locaux.md). La page /confidentialite présente une information provisoire pour les tests, pas une notice RGPD définitive. Le lancement Python local est libre par défaut (uniquement sur la boucle locale) ; le conteneur exige des identifiants en mode privé, même hors Railway. Cette protection simple ne remplace pas une validation de sécurité et de conformité. Tester uniquement avec des données fictives.

## Déploiement Railway — bêta fermée 0.2

Ne pas modifier le service historique sur main ni le service development. Préparer un service/environnement distinct uniquement si le budget le permet et si l'exploitant souhaite lancer la bêta.

1. Associer le dépôt GitHub à la branche `release/0.2`, conserver le Dockerfile racine et laisser Start Command vide. Vérifier le commit affiché.
2. Variables du service uniquement : `CARRIERES_MODE=private`, `CARRIERES_PROXY=off`, `CARRIERES_USER` et `CARRIERES_PASSWORD` uniques et robustes, `CARRIERES_PRIVACY_EMAIL` avec l'adresse dédiée. Railway fournit PORT automatiquement. Ne pas définir CARRIERES_PRIVACY_APPROVED=yes ni le mode public-beta.
3. Une seule réplique, région européenne confirmée, healthcheck /health, domaine HTTPS Railway dédié ; aucun proxy TCP, base de données ou volume. Vérifier les limites de ressources et le budget ; 256 Mio et 1 vCPU sont le point de départ proposé.
4. Avant de transmettre les identifiants, réaliser les contrôles du [plan de bêta fermée](docs/beta_fermee.md) et de la [procédure Railway](docs/verification_railway.md). Informer les testeurs selon les traitements effectifs et n'utiliser que des données fictives ou effectivement anonymisées. Ne pas partager les identifiants Railway/GitHub.
5. Pour revenir en arrière, redéployer le dernier déploiement validé dans le service concerné ou sélectionner le commit gelé correspondant. Ne pas forcer une réécriture de main ou d'une branche de release. Si nécessaire, fermer l'accès et révoquer les identifiants. La version 0.1 demeure disponible pour les usages privés de test historiques.

Les dépendances Python et les archives JavaScript sont épinglées ; les workflows vérifient les dépendances et l'image construite. La version publique de la notice ne peut être activée sans configuration et approbation ; le verrou source reste fermé. Les variables de notice sont documentées dans le [dossier RGPD](docs/dossier_rgpd_hebergement.md).

## Documentation
- [Architecture et feuille de route](docs/architecture.md)
- [Modèle de données](docs/modele_donnees.md)
- [Règles de calcul](docs/regles_calcul.md)
- [Contrôle des bases légales des fonctionnaires (consolidation 01.08.2026)](docs/bases_legales_fonctionnaires.md)
- [Contrôle des bases légales des employés (consolidation 01.08.2026)](docs/bases_legales_employes.md)
- [Supplément à 55 ans](docs/supplement_55_ans.md)
- [Employés communaux](docs/employes_communaux.md)

Ne jamais déposer de dossiers individuels réels dans ce dépôt. Les cas de test doivent être fictifs ou correctement anonymisés.

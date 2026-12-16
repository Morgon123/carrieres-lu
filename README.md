# Carrières LU

**Version de développement après 0.1 — préparation de la publication.** La référence stable est la branche [`release/0.1`](https://github.com/Morgon123/carrieres-lu/tree/release/0.1), commit `89f06dca`. Le déploiement privé actuel reste sur `main`. Voir [versionnement, retour arrière et phase 1 sécurité](docs/publication_securite.md). Le mode public est volontairement désactivé à ce stade.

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
Python 3.10+; aucune dépendance externe pour le moteur. Tests exécutés sur Python 3.12 via GitHub Actions.

```bash
python -m unittest discover -s tests -v
python -m examples.demo
```

Le moteur est accessible via `app.engine.calcul.calculer(Dossier(...))`. La computation fictive et le développement de carrière sont distincts dans le moteur, mais réunis dans un seul tableau de la fiche de traitement, sans ligne de nomination provisoire et avec les colonnes Date et Échéance. L'export Excel est disponible depuis la fiche de traitement. Il reprend le résultat affiché et les hypothèses, sans conserver de fichier sur le serveur. Le supplément à 55 ans est le seul accessoire inclus. Résultat CI moteur + interface : [21 tests réussis](https://github.com/Morgon123/carrieres-lu/actions/runs/49257778687).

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

## Déploiement Railway

1. Créer un projet Railway à partir du dépôt GitHub et de la branche main. Le Dockerfile à la racine contient la commande de démarrage; laisser le Start Command vide.
2. Dans Variables du service, définir CARRIERES_USER (identifiant choisi) et CARRIERES_PASSWORD (mot de passe fort, unique, jamais commité). Railway fournit PORT automatiquement. Si les identifiants manquent, l'application hébergée refuse l'accès.
3. Dans Settings / Deploy, configurer Healthcheck Path : /health. Déployer les modifications.
4. Dans Settings / Networking / Public Networking, générer un domaine HTTPS. Ouvrir le domaine et s'authentifier avec les identifiants choisis. Ne pas utiliser HTTP sans TLS.

Le Dockerfile utilise Python 3.12 et un utilisateur non-root. Aucun service de base de données ni volume n'est nécessaire. L'authentification HTTP Basic est destinée au prototype de test, pas à un déploiement administratif; utiliser uniquement des dossiers fictifs ou anonymisés. Railway peut facturer les ressources consommées.

Les dépendances Python et l'image Docker sont désormais verrouillées. Le workflow Audit de sécurité contrôle les dépendances et l'image construite ; consulter ses résultats avant toute promotion vers la production. Voir [publication_securite.md](docs/publication_securite.md).

## Documentation
- [Architecture et feuille de route](docs/architecture.md)
- [Modèle de données](docs/modele_donnees.md)
- [Règles de calcul](docs/regles_calcul.md)
- [Contrôle des bases légales des fonctionnaires (consolidation 01.08.2026)](docs/bases_legales_fonctionnaires.md)
- [Contrôle des bases légales des employés (consolidation 01.08.2026)](docs/bases_legales_employes.md)
- [Supplément à 55 ans](docs/supplement_55_ans.md)
- [Employés communaux](docs/employes_communaux.md)

Ne jamais déposer de dossiers individuels réels dans ce dépôt. Les cas de test doivent être fictifs ou correctement anonymisés.

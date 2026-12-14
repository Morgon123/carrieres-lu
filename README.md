# Carrières LU

Application web d’établissement et de simulation des carrières des fonctionnaires au Luxembourg.

## Objectif
Produire une chronologie explicable des grades, échelons et points indiciaires à partir de données individuelles et de règles statutaires, avec export Excel.

## Périmètre de la première version (validé le 14 décembre 2026)
La première version est exclusivement consacrée aux fonctionnaires communaux relevant du régime statutaire actuellement applicable. Les fonctionnaires de l'État, les employés communaux, les anciens régimes et la reconstitution de carrières nécessitant des dispositions transitoires entre régimes sont hors périmètre initial. La simulation couvre une carrière sans interruption, jusqu'au dernier échelon du dernier grade accessible sans limite d'âge. La durée normale du service provisoire est sélectionnable (24 ou 36 mois). Les accessoires de traitement seront ajoutés après validation du moteur de base. La date de référence juridique et les textes applicables seront identifiés et validés avant implémentation. Le moteur et l'interface web sont implémentés. Trois fiches B1 de référence concordent intégralement pour le traitement de base; la validation indépendante des autres groupes et la vérification législative restent à effectuer.

## Architecture proposée
- Python, FastAPI, Jinja2, JavaScript natif, unittest; openpyxl prévu pour l'export.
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

Le moteur est accessible via `app.engine.calcul.calculer(Dossier(...))`. La computation fictive et le développement de carrière sont séparés. L'export Excel et les accessoires ne sont pas encore implémentés. Résultat CI moteur + interface : [21 tests réussis](https://github.com/Morgon123/carrieres-lu/actions/runs/49257778687).

## Lancer l'interface web en local

Depuis la racine du dépôt, avec Python 3.10+ (3.12 testé) :

```bash
python -m venv .venv
```

Sous Windows PowerShell, sans activation obligatoire :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Sous Linux/macOS :

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrir http://127.0.0.1:8000. Pour les tests de l'interface, installer requirements-dev.txt avant d'exécuter unittest. L'interface utilise FastAPI, Jinja2 et JavaScript natif (pas de CDN). Le prototype ne possède ni authentification ni stockage de dossiers : ne pas exposer sur Internet ou sur un réseau non maîtrisé. Tester avec des données fictives.

## Documentation
- [Architecture et feuille de route](docs/architecture.md)
- [Modèle de données](docs/modele_donnees.md)
- [Règles de calcul](docs/regles_calcul.md)

Ne jamais déposer de dossiers individuels réels dans ce dépôt. Les cas de test doivent être fictifs ou correctement anonymisés.

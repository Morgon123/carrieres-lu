# Carrières LU

Application web d’établissement et de simulation des carrières des fonctionnaires au Luxembourg.

## Objectif
Produire une chronologie explicable des grades, échelons et points indiciaires à partir de données individuelles et de règles statutaires, avec export Excel.

## Périmètre de la première version (validé le 14 décembre 2026)
La première version est exclusivement consacrée aux fonctionnaires communaux relevant du régime statutaire actuellement applicable. Les fonctionnaires de l'État, les employés communaux, les anciens régimes et la reconstitution de carrières nécessitant des dispositions transitoires entre régimes sont hors périmètre initial. La simulation couvre une carrière sans interruption, jusqu'au dernier échelon du dernier grade accessible sans limite d'âge. La durée normale du service provisoire est sélectionnable (24 ou 36 mois). Les accessoires de traitement seront ajoutés après validation du moteur de base. La date de référence juridique et les textes applicables seront identifiés et validés avant implémentation. Le moteur de simulation est implémenté et les premiers tests automatisés réussissent. La validation métier sur des dossiers de référence et la vérification législative indépendante restent à effectuer.

## Architecture proposée
- Python, FastAPI, Jinja2/HTMX, Pydantic, openpyxl, pytest.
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

Le moteur est accessible via `app.engine.calcul.calculer(Dossier(...))`. La computation fictive et le développement de carrière sont séparés. L'interface web, l'export et les accessoires ne sont pas encore implémentés. Premier résultat CI : [13 tests réussis](https://github.com/Morgon123/carrieres-lu/actions/runs/49256074213).

## Documentation
- [Architecture et feuille de route](docs/architecture.md)
- [Modèle de données](docs/modele_donnees.md)
- [Règles de calcul](docs/regles_calcul.md)

Ne jamais déposer de dossiers individuels réels dans ce dépôt. Les cas de test doivent être fictifs ou correctement anonymisés.

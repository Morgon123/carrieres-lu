# Carrières LU

Application web d’établissement et de simulation des carrières des fonctionnaires au Luxembourg.

## Objectif
Produire une chronologie explicable des grades, échelons et points indiciaires à partir de données individuelles et de règles statutaires, avec export Excel.

## Périmètre initial proposé
Fonctionnaires communaux; régime actuel en priorité. Les régimes historiques et étatiques seront ajoutés progressivement. Aucun calcul légal n'est encore implémenté ni validé.

## Architecture proposée
- Python, FastAPI, Jinja2/HTMX, Pydantic, openpyxl, pytest.
- Données statutaires CSV UTF-8 séparées par des points-virgules.
- Moteur de calcul événementiel indépendant de l'interface et de l'export.
- Règles datées et référencées; distinction entre droits acquis, décisions et projections.
- Pas de stockage permanent des données personnelles par défaut.

## Documentation
- [Architecture et feuille de route](docs/architecture.md)
- [Modèle de données](docs/modele_donnees.md)
- [Règles de calcul](docs/regles_calcul.md)

Ne jamais déposer de dossiers individuels réels dans ce dépôt. Les cas de test doivent être fictifs ou correctement anonymisés.

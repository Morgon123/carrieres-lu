# Carrières LU

**Application de bureau pour l’établissement et la simulation des carrières des fonctionnaires et employés communaux au Luxembourg.**

Carrières LU est un projet indépendant et non officiel, développé à des fins pédagogiques, de simulation et de test. L’objectif est de produire une chronologie explicable des grades, des échelons et des points indiciaires en fonction de la situation individuelle et des règles statutaires.

> Le développement se concentre désormais sur une application native **Rust / Slint pour Windows**. L’ancienne application web a été conservée comme référence historique ; elle n’est plus l’interface principale du projet.

## Application de bureau

La version Rust fonctionne localement, sans serveur applicatif ni connexion Internet nécessaire pour le calcul ou la gestion des dossiers.

- **Simulation rapide** : calcul d'une carrière sans saisie de nom, de prénom ou de matricule ni enregistrement d'un dossier.
- **Gestion de dossiers** : fiches individuelles, conservation locale des carrières, recherche et révisions propres à chaque personne.
- **Calcul explicable** : bonification d'ancienneté, service provisoire ou période d'initiation, avancements en traitement et en échelon, examens, formations et supplément personnel à partir de 55 ans.
- **Export PDF** : fiche de carrière, conditions et hypothèses, références légales cliquables.
- **Protection des dossiers** : coffre SQLCipher chiffré, accès par mot de passe, clé de récupération, verrouillage et sauvegardes chiffrées.

Les PDF exportés ne sont pas chiffrés. Leur utilisation, leur conservation et leur transmission doivent être protégées séparément. Un coffre chiffré ne protège pas contre tous les risques d'un poste compromis ou d'une session ouverte.

## État du projet

| Composant | Statut |
| --- | --- |
| Application Rust / Slint (Windows x64) | Développement principal |
| Version 0.2.4-rc1 | Version candidate destinée aux essais ; recette Windows à vérifier dans le CI |
| Moteur Python | Référence de comparaison et de tests |
| Application web historique | Développement suspendu ; éventuel simulateur anonyme à terme |

**Code Rust actuel : [branche `audit/rust-0.2.4`](https://github.com/Morgon123/carrieres-lu/tree/audit/rust-0.2.4).** Le dépôt conserve la branche `main` et les anciennes versions web ; pour consulter ou compiler le code Rust, sélectionner la branche de développement indiquée ci-dessus.

### Télécharger et tester

La construction Windows du candidat produit, si l'ensemble des contrôles réussit, une archive autonome ZIP avec sa somme SHA-256. Les artefacts de CI sont temporaires et ne constituent pas une publication officielle.

- [Construction Windows 0.2.4-rc1](https://github.com/Morgon123/carrieres-lu/actions/runs/51351683200)
- [Guide d'utilisation et de construction de l'application Rust](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/rust-desktop.md)
- [Checklist de recette du candidat](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/audit-0.2.4/recette-rc1.md)

Extraire l'archive et lancer `CarrieresLU-Rust.exe`. Le candidat est expérimental et non signé. Utiliser exclusivement des données fictives pendant les essais, de préférence avec un compte Windows de test séparé. Aucune bêta publique n'est annoncée.

## Périmètre du calcul

Le simulateur couvre les fonctionnaires et employés communaux des régimes actuels, dans les 34 sous-groupes proposés. Il applique les règles au **1er août 2026**, quelles que soient les dates saisies. La projection suppose une carrière sans interruption, jusqu'au dernier échelon du dernier grade accessible, sans modéliser les limites d'âge ou la retraite.

Les anciens régimes, les dispositions transitoires, les fonctionnaires de l'État, le groupe D1 des employés et les autres accessoires de rémunération ne sont pas pris en charge. La simulation ne vérifie pas à elle seule les conditions administratives d'admissibilité, les décisions individuelles ou les droits effectivement acquis.

Les références légales, les conventions de calcul et les hypothèses sont distinguées dans les résultats. Les tests indépendants couvrent notamment les grilles indiciaires, les échéances et reclassements, les combinaisons de conditions et le choix de l'ordre le plus favorable lorsque deux avancements sont concomitants.

**Les résultats doivent être vérifiés.** Ils ne valent ni décision administrative ni certification juridique. Certaines réserves documentaires, les essais manuels Windows et la restauration des sauvegardes restent à vérifier avant toute diffusion publique.

## Architecture et développement

- **Rust** : moteur de calcul événementiel, gestion des dossiers et exports PDF.
- **Slint** : interface graphique native.
- **SQLite / SQLCipher** : coffre local chiffré et révisions.
- **CSV UTF-8** : catalogue statutaire, grilles et références légales.
- **Python** : ancien moteur conservé pour la parité des résultats ; utilisé pour les tests, pas requis pour exécuter l'application Windows autonome.

Le moteur de calcul est séparé de l'interface et de la présentation des résultats. Les tests Rust comparent les calculs à des attentes indépendantes ainsi qu'au moteur Python de référence.

Pour compiler depuis les sources, avec Rust et l'outillage Windows MSVC (voir les prérequis détaillés dans le guide) :

```bash
git clone --branch audit/rust-0.2.4 --single-branch https://github.com/Morgon123/carrieres-lu.git
cd carrieres-lu/rust-desktop
cargo build --locked --release
```

## Ancienne application web et perspectives

Carrières LU a débuté comme application web (Python, FastAPI, Jinja2 et JavaScript). Les versions [0.1](https://github.com/Morgon123/carrieres-lu/tree/release/0.1) et [0.2](https://github.com/Morgon123/carrieres-lu/tree/release/0.2) sont conservées comme références historiques, sans changement de leur code.

Le développement privilégie désormais le stockage et le traitement locaux pour la gestion de dossiers individuels. Une interface web pourrait être réintroduite ultérieurement, exclusivement pour la **simulation anonyme**, sans création de dossier ni compte de gestion, sans champs d'identité tels que le nom et le matricule, et sans stockage permanent des simulations sur un serveur. Ce scénario resterait à concevoir et à valider avant toute mise en ligne.

## Documentation

- [Application Rust / Slint](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/rust-desktop.md)
- [Audit juridique et métier 0.2.4](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/audit-0.2.4/README.md)
- [Recette de la version candidate](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/audit-0.2.4/recette-rc1.md)
- [Règles de calcul](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/regles_calcul.md)
- [Fonctionnaires communaux : bases légales](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/bases_legales_fonctionnaires.md)
- [Employés communaux : bases légales](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/bases_legales_employes.md)
- [Supplément à 55 ans](https://github.com/Morgon123/carrieres-lu/blob/audit/rust-0.2.4/docs/supplement_55_ans.md)

Ne jamais déposer de dossiers individuels réels, de mots de passe, de clés de récupération ou de sauvegardes contenant des données personnelles dans ce dépôt. Les cas de test, exemples et rapports partagés doivent utiliser des données fictives, ou des données effectivement anonymisées.

# Bonification d'ancienneté

## Règles métier confirmées le 14 décembre 2026

### Saisie
Chaque période déclarée comporte exactement trois champs : employeur, date de début, date de fin. Pas de catégorie d'employeur ni de taux d'occupation pour ce calcul. Nombre de périodes libre, y compris zéro. Ajouter automatiquement une période « Service provisoire » allant de la nomination provisoire à la nomination définitive; elle est recalculée si les dates changent et ne peut pas être supprimée ou modifiée directement.

### Report des dates
Appliquer séparément aux deux dates de chaque période, y compris le service provisoire :
- Si le jour est 1, conserver la date.
- Sinon, reporter au premier jour du mois suivant, y compris le changement d'année.
Conserver les dates originales pour affichage et traçabilité.

### Durée
Sur les dates reportées, durée en mois = 12 × (année fin − année début) + (mois fin − mois début).
Si les dates retenues sont identiques, durée nulle. Pas d'ajout d'un jour ou d'un mois à la date de fin.
Afficher années = quotient entier de la durée par 12, mois = reste.
Sommer les durées de toutes les périodes, y compris le service provisoire. Ne pas arrondir en années ni appliquer d'autres coefficients.

### Date de début fictif de la carrière
Soustraire la somme des mois à la date de nomination définitive. Le choix de la date réelle ou reportée comme ancre lorsqu'elle n'est pas le premier du mois reste à confirmer; l'instruction littérale désigne la nomination définitive réelle. La convention de soustraction en fin de mois n'est pas encore confirmée.

### Cas pratiques
| Début original | Fin originale | Début retenu | Fin retenue | Mois |
|---|---|---|---|---:|
| 2018-03-15 | 2020-08-20 | 2018-04-01 | 2020-09-01 | 29 |
| 2021-02-01 | 2022-06-12 | 2021-02-01 | 2022-07-01 | 17 |
| 2025-01-01 | 2027-01-01 | 2025-01-01 | 2027-01-01 | 24 |
| 2024-01-05 | 2024-01-31 | 2024-02-01 | 2024-02-01 | 0 |
| 2024-12-31 | 2025-02-01 | 2025-01-01 | 2025-02-01 | 1 |

Pour les trois premières lignes (la troisième est le service provisoire), total 70 mois = 5 ans 10 mois. Nomination définitive 2027-01-01 : début fictif 2021-03-01.

### Contrôles proposés
Rejeter les dates de fin antérieures au début original et les champs incomplets d'une période saisie. Signaler les chevauchements et les périodes antérieures au service provisoire qui le dépassent, sans fusion ni déduction automatique tant que la règle applicable n'est pas confirmée. L'utilisateur a demandé la somme des périodes; aucun autre traitement des chevauchements, plafonds ou critères d'admissibilité n'a été spécifié.

### Résultat et export
Afficher employeur, dates originales, dates retenues, durée en années/mois, total de bonification et date de début fictif. Cette présentation est proposée pour l'interface et l'export Excel. Pas de données personnelles dans GitHub.

Statut : spécification métier confirmée par l'utilisateur, pas de vérification législative indépendante; implémentation à venir.

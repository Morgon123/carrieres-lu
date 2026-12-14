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
Soustraire la somme des mois à la date de nomination définitive. La nomination provisoire doit impérativement être le premier d'un mois; la durée du service provisoire et sa réduction étant exprimées en mois entiers, la nomination définitive et le début fictif sont également des premiers de mois. Aucun report de ces dates ni convention de fin de mois n'est nécessaire.

### Cas pratiques
| Début original | Fin originale | Début retenu | Fin retenue | Mois |
|---|---|---|---|---:|
| 2018-03-15 | 2020-08-20 | 2018-04-01 | 2020-09-01 | 29 |
| 2021-02-01 | 2022-06-12 | 2021-02-01 | 2022-07-01 | 17 |
| 2025-01-01 | 2027-01-01 | 2025-01-01 | 2027-01-01 | 24 |
| 2024-01-05 | 2024-01-31 | 2024-02-01 | 2024-02-01 | 0 |
| 2024-12-31 | 2025-02-01 | 2025-01-01 | 2025-02-01 | 1 |

Pour les trois premières lignes (la troisième est le service provisoire), total 70 mois = 5 ans 10 mois. Nomination définitive 2027-01-01 : début fictif 2021-03-01.

### Contrôles bloquants
- La nomination provisoire doit être le premier jour d'un mois. Rejeter toute autre date, sans la reporter automatiquement.
- Rejeter toute période dont la fin originale précède le début original et toute période incomplète.
- Les périodes déclarées ne peuvent se chevaucher. Vérifier les dates originales avant report, même si le report ferait disparaître le chevauchement.
- Aucune période déclarée ne peut dépasser la nomination provisoire : début et fin doivent lui être antérieurs ou égaux.
- Convention technique retenue, cohérente avec le décompte par différence de dates : périodes semi-ouvertes [début, fin), donc fin égale au début de la suivante autorisée; une période de durée nulle ne consomme pas d'intervalle. Cette convention de frontière est à confirmer si nécessaire.
- Bloquer le calcul et l'export final tant qu'une erreur subsiste. Ne pas fusionner, tronquer ni corriger silencieusement les périodes. Revalider toutes les périodes en cas de modification de la nomination provisoire.

### Cas de validation supplémentaires
- Nomination provisoire 2025-01-15 : invalide.
- Nomination provisoire 2025-01-01, période finissant 2025-01-02 : invalide.
- Nomination provisoire 2025-01-01, période finissant 2024-12-31 : valide; fin retenue 2025-01-01.
- Deux périodes 2024-01-01 → 2024-06-15 et 2024-06-10 → 2024-12-01 : invalides (chevauchement original).
- Deux périodes 2024-01-01 → 2024-06-01 et 2024-06-01 → 2024-12-01 : valides selon la convention de frontière retenue.

### Résultat et export
Afficher employeur, dates originales, dates retenues, durée en années/mois, total de bonification et date de début fictif. Cette présentation est proposée pour l'interface et l'export Excel. Pas de données personnelles dans GitHub.

Statut : spécification métier confirmée par l'utilisateur; principes de bonification confirmés par art. 5 (1)-(2) du RGD traitements consolidé au 01.08.2026 et circulaire ministérielle n° 3757, section 1.2, p. 4-5 (régime depuis 01.01.2020). La pondération de l'art. 8 du RGD du 14.08.2017 n'est pas appliquée au régime actuel; abrogation formelle non vérifiée. Voir [bases légales](bases_legales_fonctionnaires.md). Les conventions de frontière et de présentation demeurent distinctes des règles explicites. Moteur et tests automatisés implémentés.

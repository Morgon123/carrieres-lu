# Avancements en échelon et computation du traitement initial

Règles métier communiquées par l'utilisateur le 14 décembre 2026; pas de vérification législative indépendante.

## Computation fictive avant la nomination définitive
1. À la date de début fictif de la carrière (voir bonification_anciennete.md), partir du traitement de début de carrière : grade de computation et echelon_base_traitement_initial dans carrieres.csv (actuellement échelon 3 pour les sept carrières).
2. Premier avancement en échelon 12 mois après le début fictif.
3. Avancements suivants tous les 24 mois, dans l'ordre des échelons de la grille applicable, jusqu'au dernier échelon du grade ou à la nomination définitive.
4. Le traitement initial à la nomination définitive résulte de cette computation fictive. Ne pas confondre les points de cette computation avec le traitement réellement perçu pendant le service provisoire (échelon 4 du grade de computation).
5. La nomination définitive ne réinitialise pas le délai en cours. Si l'échéance suivante est postérieure à la nomination, elle reste inchangée. Une échéance exactement à la nomination définitive donne lieu à un avancement en échelon à cette date, mais doit apparaître distinctement dans le développement de la carrière : inscrire d'abord la nomination définitive avec le classement issu des échéances strictement antérieures, puis l'avancement en échelon à la même date. Le classement final de cette journée inclut l'avancement; la prochaine échéance est alors à 24 mois, sauf classement terminal. Ne pas compter cet avancement dans la computation fictive ET dans la carrière réelle.

## Règle commune après la nomination
- Tant que l'agent n'est pas au dernier échelon de son grade, conserver la prochaine échéance de progression en échelon, même lorsqu'un avancement en grade ou une promotion intervient entre deux échéances.
- À chaque échéance, avancer d'une position dans le grade applicable à cette date, puis fixer l'échéance suivante à 24 mois, sauf si le dernier échelon est atteint.
- Au dernier échelon, suspendre le calendrier : aucun avancement en échelon et aucun cumul du temps d'attente en vue du prochain échelon.
- Si un avancement ou une promotion classe l'agent à un échelon non terminal après une période au dernier échelon, repartir de la date de cet avancement ou promotion, avec une nouvelle échéance à 24 mois.
- Si le nouveau classement est également au dernier échelon, rester en attente. Aucun avancement ne peut dépasser le dernier échelon de la grille; si un avancement ordinaire simultané à un changement de grade ne peut plus augmenter l'échelon, conserver le dernier échelon.
- Si un changement de grade conduit directement au dernier échelon, suspendre le calendrier à cette date.

Le classement dans le grade de destination relève de la règle distincte décrite dans [avancement_grade.md](avancement_grade.md). Le dernier échelon est déterminé d'après l'ordre de la grille de la carrière et du grade, allongements compris.

## État minimal du moteur
Carrière, grade, échelon, prochaine date d'avancement en échelon (date ou nulle si bloqué au dernier échelon). La date est initialisée au début fictif + 12 mois, puis calculée selon les règles ci-dessus. L'ancienneté non consommée est implicitement conservée par l'échéance inchangée.

## Cas pratiques à transformer en tests
### Computation fictive A1
Début fictif 2020-01-01; nomination définitive 2024-07-01.
- 2020-01-01 : grade 12, échelon 3, 320 points (fictif).
- 2021-01-01 : échelon 4, 340 points (fictif).
- 2023-01-01 : échelon 5, 360 points (fictif).
- 2024-07-01 : nomination définitive, grade 12, échelon 5, 360 points; prochaine échéance 2025-01-01.
- 2025-01-01 : échelon 6, 380 points.

### Simultanéité avec la nomination définitive (A1)
Début fictif 2022-01-01; nomination définitive 2025-01-01.
- Computation fictive : 2022-01-01, grade 12, échelon 3 (320); 2023-01-01, échelon 4 (340).
- Développement de la carrière : 2025-01-01, nomination définitive au grade 12, échelon 4 (340); deuxième ligne le même jour, avancement en échelon au grade 12, échelon 5 (360).
- Prochaine échéance 2027-01-01, échelon 6 (380).
- Les deux événements de 2025 sont conservés distinctement dans le résultat et l'export, dans cet ordre.

### Continuité lors d'un changement de grade
Échéance suivante 2030-01-01; promotion 2029-07-01 vers un échelon non terminal alors que l'agent n'était pas au dernier échelon : échéance inchangée au 2030-01-01.

### Blocage au dernier échelon
Dernier échelon atteint le 2030-01-01; promotion le 2034-07-01 vers un échelon non terminal : prochaine échéance 2036-07-01. Si le nouveau classement est terminal, aucune échéance.

## Présentation confirmée
Un tableau unique, sans ligne de nomination provisoire, avec Date (début fictif, nomination définitive, changements de grade), Gr./Éch., Échéance (avancements en échelon fictifs et réels), Points et Remarques. Les événements simultanés restent sur des lignes distinctes. La computation fictive reste séparée dans le moteur uniquement.

Statut : règles implémentées dans app/engine/calcul.py; premiers tests automatisés réussis. Validation métier indépendante à effectuer.

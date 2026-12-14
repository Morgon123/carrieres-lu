# Classement lors d'un avancement en grade ou d'une promotion

Règles métier communiquées par l'utilisateur le 14 décembre 2026. Aucune vérification législative indépendante.

## Règle commune
Utiliser les grilles effectives de la carrière (allongements compris). Les échelons sont parcourus selon leur ordre. « Supérieur » signifie strictement supérieur en points indiciaires, jamais égal.

### Agent non classé au dernier échelon du grade d'origine
1. Prendre l'échelon suivant dans le grade d'origine, pour le calcul uniquement.
2. Chercher le premier échelon du grade de destination dont les points sont strictement supérieurs à ceux de cet échelon intermédiaire.
3. Retenir cet échelon de destination.

### Agent classé au dernier échelon du grade d'origine
1. Chercher le premier échelon du grade de destination dont les points sont strictement supérieurs aux points actuels.
2. Prendre l'échelon suivant dans le grade de destination s'il existe; sinon rester au dernier échelon.
3. Retenir l'échelon ainsi obtenu.

Les étapes intermédiaires ne sont pas des avancements en échelon ordinaires et ne consomment pas leur échéance. Appliquer le calendrier défini dans avancement_echelon.md au classement final de chaque événement réel.

## Plafonnement (confirmé le 14 décembre 2026)
Un classement ne peut jamais dépasser le dernier échelon de la grille effective du grade de destination. Si l'échelon suivant n'existe pas, conserver le dernier échelon. Aucun échelon ni point indiciaire supplémentaire fictif. Le calendrier des avancements ordinaires est suspendu tant que le classement est terminal.

## Simultanéité
Si un avancement en échelon ordinaire et un changement de grade sont dus à la même date, simuler les deux ordres sur des copies indépendantes de la même situation initiale :
- A : changement de grade, puis avancement en échelon ordinaire.
- B : avancement en échelon ordinaire, puis changement de grade (retester si l'agent est au dernier échelon après l'avancement ordinaire).

Si l'ordre A conduit déjà au dernier échelon après le changement de grade, l'avancement ordinaire ne peut pas augmenter ce classement : conserver le dernier échelon et comparer avec B. Comparer l'ordre des échelons finaux dans le même grade de destination. Retenir le plus élevé; à égalité, retenir A. Conserver la chronologie et les états intermédiaires de la branche choisie; ne pas mélanger les deux branches. Dans le développement de la carrière et l'export, afficher distinctement les deux événements sur deux lignes à la même date, dans l'ordre retenu. Les étapes internes servant au calcul du classement ne constituent pas des lignes d'avancement ordinaires. Si l'échéance ordinaire ne produit aucune hausse en raison du plafond, la signaler comme sans effet (ne pas inventer d'échelon). L'échéance ordinaire consommée ne doit pas être consommée deux fois. Si le classement final n'est pas terminal, la prochaine échéance après un avancement ordinaire effectué à cette date est à 24 mois; sinon aucune échéance.

## Cas pratiques issus des grilles CSV
- A1, grade 12 échelon 5 (360) → grade 13 : échelon 6 origine (380), puis échelon 5 destination (395).
- A1, grade 12 échelon 9 (425, dernier) → grade 13 : échelon 8 destination (440), puis échelon 9 destination (455). Nouvelle échéance ordinaire 24 mois après changement.
- A2, grade 10 échelon 9 (338), simultanéité vers grade 11 : A = échelon 9 (365) puis 10 (380); B = échelon 10 origine (350), intermédiaire échelon 11 origine (362), puis échelon 9 destination (365). Retenir A.
- C2bis_TRANSPORT, grade 7bis échelon 2 (210), simultanéité vers grade 8 : A = échelon 3 (221) puis 4 (230); B = échelon 3 origine (220), intermédiaire échelon 4 origine (230), puis échelon 5 destination (239). Retenir B.
- A1, grade 12 échelon 3 (320), simultanéité vers grade 13 : A = échelon 3 (360) puis 4 (380); B = échelon 4 origine (340), intermédiaire échelon 5 origine (360), puis échelon 4 destination (380). Égalité : retenir A.
Ces exemples testent la fonction de classement, sans supposer que toutes ces situations sont atteignables avec les règles de dates.

## Cas limites résolus par plafonnement
- C2bis_TRANSPORT : dernier échelon du grade 7bis (320) → grade 8, échelon 14 (332), dernier échelon; aucun ajout supplémentaire.
- C2bis_MUNICIPAL : dernier échelon du grade 6 (270) → grade 7, échelon 12 (272), dernier échelon; aucun ajout supplémentaire.
- En simultanéité depuis l'avant-dernier échelon des deux grades d'origine ci-dessus, les deux ordres aboutissent au dernier échelon de destination. Retenir A (grade puis échelon, sans augmentation au-delà du plafond). Aucune prochaine échéance ordinaire tant que l'agent est au dernier échelon.
- Si aucun échelon strictement supérieur n'existe dès la recherche initiale (cas distinct du plafonnement de l'échelon supplémentaire), signaler l'impossibilité; règle à définir si ce cas se présente dans une future grille. Aucun cas de ce type n'a été détecté dans les grilles actuelles.

Statut : règles de classement, simultanéité et plafonnement confirmées pour les grilles actuelles. Moteur et tests automatisés implémentés; premier passage CI réussi. Validation métier indépendante à effectuer.

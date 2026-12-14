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
2. Prendre l'échelon suivant dans le grade de destination.
3. Retenir ce dernier échelon.

Les étapes intermédiaires ne sont pas des avancements en échelon ordinaires et ne consomment pas leur échéance. Appliquer le calendrier défini dans avancement_echelon.md au classement final de chaque événement réel.

## Simultanéité
Si un avancement en échelon ordinaire et un changement de grade sont dus à la même date, simuler les deux ordres sur des copies indépendantes de la même situation initiale :
- A : changement de grade, puis avancement en échelon ordinaire.
- B : avancement en échelon ordinaire, puis changement de grade (retester si l'agent est au dernier échelon après l'avancement ordinaire).

Comparer l'ordre des échelons finaux dans le même grade de destination. Retenir le plus élevé; à égalité, retenir A. Conserver la chronologie et les états intermédiaires de la branche choisie; ne pas mélanger les deux branches. L'échéance ordinaire consommée ne doit pas être consommée deux fois. Si le classement final n'est pas terminal, la prochaine échéance après un avancement ordinaire effectué à cette date est à 24 mois; sinon aucune échéance.

## Cas pratiques issus des grilles CSV
- A1, grade 12 échelon 5 (360) → grade 13 : échelon 6 origine (380), puis échelon 5 destination (395).
- A1, grade 12 échelon 9 (425, dernier) → grade 13 : échelon 8 destination (440), puis échelon 9 destination (455). Nouvelle échéance ordinaire 24 mois après changement.
- A2, grade 10 échelon 9 (338), simultanéité vers grade 11 : A = échelon 9 (365) puis 10 (380); B = échelon 10 origine (350), intermédiaire échelon 11 origine (362), puis échelon 9 destination (365). Retenir A.
- C2bis_TRANSPORT, grade 7bis échelon 2 (210), simultanéité vers grade 8 : A = échelon 3 (221) puis 4 (230); B = échelon 3 origine (220), intermédiaire échelon 4 origine (230), puis échelon 5 destination (239). Retenir B.
- A1, grade 12 échelon 3 (320), simultanéité vers grade 13 : A = échelon 3 (360) puis 4 (380); B = échelon 4 origine (340), intermédiaire échelon 5 origine (360), puis échelon 4 destination (380). Égalité : retenir A.
Ces exemples testent la fonction de classement, sans supposer que toutes ces situations sont atteignables avec les règles de dates.

## Cas limites détectés dans les grilles (à confirmer)
L'application stricte des règles ne donne pas toujours un échelon existant.
- C2bis_TRANSPORT : dernier échelon du grade 7bis = 320; premier échelon supérieur du grade 8 = échelon 14 (332), qui est déjà le dernier. Il n'existe pas d'échelon supplémentaire.
- C2bis_MUNICIPAL : dernier échelon du grade 6 = 270; premier échelon supérieur du grade 7 = échelon 12 (272), qui est déjà le dernier.
- En simultanéité depuis l'avant-dernier échelon des deux grades d'origine ci-dessus, l'ordre A arrive au dernier échelon avant l'avancement ordinaire; l'ordre B arrive au dernier échelon d'origine puis ne trouve pas d'échelon supplémentaire en destination. Préciser le plafonnement et le traitement de l'échéance.
- Si aucun échelon strictement supérieur n'existe, ne pas inventer de règle; signaler l'impossibilité et demander validation métier. Les grilles actuelles ont été parcourues; aucun autre cas de classement ordinaire sans résultat n'a été détecté selon la règle stricte.

Statut : règle principale confirmée; traitement des plafonds à préciser. Pas de moteur ni tests automatisés implémentés.

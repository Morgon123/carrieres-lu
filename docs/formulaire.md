# Formulaire individuel

## Champs confirmés le 14 décembre 2026
- Nom (nom et prénom dans la maquette), date de naissance, date de nomination provisoire : obligatoires. La nomination provisoire doit impérativement être le premier d'un mois; une autre date est une erreur bloquante.
- Réduction du service provisoire : facultative, nombre entier compris entre 0 et 12 mois inclus, 0 par défaut. Toute valeur hors limites ou non entière est une erreur bloquante.
- Date de réussite de l'examen de promotion, si applicable : facultative.
- Date d'accomplissement des 12 jours de formation continue (cycle de management public pour A1) : facultative.
- Date d'accomplissement des 30 jours de formation continue : facultative.
- Nomination définitive : calculée à partir de la nomination provisoire, de la durée normale du service provisoire et de sa réduction.
- Groupe de traitement et sous-groupe de traitement : sélectionner le groupe puis un sous-groupe parmi les options correspondantes de data/sous_groupes.csv. Le sous-groupe est conservé dans les données individuelles et affiché dans le résultat et l'export Excel. Pour A1, A2, B1, C1 et C2, il n'a aucun effet sur le calcul; pour C2bis, il détermine la carrière. La sélection du sous-groupe est proposée comme obligatoire pour éviter une identification statutaire incomplète.

## Interprétation des dates facultatives
Une date facultative renseignée est utilisée après report de sa prise d'effet au premier jour du mois suivant si elle n'est pas déjà le premier jour du mois. Conserver la date originale et la date d'effet. Appliquer ce principe aux examens et formations, y compris au deuxième examen transport si ce champ est retenu. Si elle est vide, la condition est supposée remplie à la première date où elle est nécessaire. Cette hypothèse doit être signalée dans le résultat et l'export, et ne constitue pas un fait administratif constaté. La dispense à 50 ans autorise uniquement l'avancement concerné sans examen; les changements de grade ultérieurs nécessitent la réussite de l'examen. Pour distinguer une date vide (condition supposée remplie) d'un examen jamais réussi, prévoir une option explicite « Examen non réussi / non présenté » (proposition d'interface à valider), mutuellement exclusive avec une date de réussite. Voir examen_promotion.md.

## Propositions techniques à confirmer
- Taux de tâche durant le service provisoire : 100 % par défaut, 75 % ou 50 % en option (durée normale 24 ou 36 mois selon les sources fournies).
- Date de nomination définitive : ajout de la durée nette en mois calendaires à la nomination provisoire, toujours le premier du mois. La date calculée est donc également le premier du mois.
- C2bis transport : prévoir la date du deuxième examen et du classement en rang utile; modalités de saisie à confirmer.

## Bonification d'ancienneté
Trois champs par période : employeur, date de début, date de fin. Nombre de périodes libre. Interdire les chevauchements entre périodes déclarées et toute période dépassant la nomination provisoire. Bloquer le calcul en cas d'erreur. Ajouter automatiquement la période du service provisoire (nomination provisoire → nomination définitive), non modifiable directement. Afficher les dates retenues, la durée de chaque période, le total en années/mois et la date de début fictif de la carrière. Voir [bonification_anciennete.md](bonification_anciennete.md).

Aucun dossier nominatif ne doit être enregistré dans GitHub.

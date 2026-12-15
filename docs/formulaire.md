# Formulaire individuel

## Champs confirmés le 14 décembre 2026
- Nom (nom et prénom dans la maquette), date de naissance, date de nomination provisoire : obligatoires. La nomination provisoire doit impérativement être le premier d'un mois; une autre date est une erreur bloquante.
- Réduction du service provisoire : facultative, nombre entier compris entre 0 et 12 mois inclus, 0 par défaut. Toute valeur hors limites ou non entière est une erreur bloquante.
- Durée normale du service provisoire : choix 24 ou 36 mois (24 par défaut proposé).
- Date de réussite de l'examen de promotion, si applicable : facultative.
- Date de réussite du deuxième examen de promotion : champ facultatif réservé à C2bis transport. Si vide, aucun accès au niveau supérieur (grade 7 maximum sous réserve des autres conditions).
- Date d'accomplissement des 12 jours de formation continue (cycle de management public pour A1) : facultative.
- Date d'accomplissement des 30 jours de formation continue : facultative.
- Nomination définitive : calculée à partir de la nomination provisoire, de la durée normale du service provisoire et de sa réduction.
- Groupe de traitement et sous-groupe de traitement : sélectionner le groupe puis un sous-groupe parmi les options correspondantes de data/sous_groupes.csv. Le sous-groupe est conservé dans les données individuelles et affiché dans le résultat et l'export Excel. Pour A1, A2, B1, C1 et C2, il n'a aucun effet sur le calcul; pour C2bis, il détermine la carrière. La sélection du sous-groupe est proposée comme obligatoire pour éviter une identification statutaire incomplète.

## Interprétation des dates facultatives
Une date facultative renseignée est utilisée après report de sa prise d'effet au premier jour du mois suivant si elle n'est pas déjà le premier jour du mois. Conserver la date originale et la date d'effet. Appliquer ce principe aux examens et formations, y compris au deuxième examen transport. Sauf pour ce deuxième examen, si elle est vide, la condition est supposée remplie à la première date où elle est nécessaire. Le deuxième examen transport vide bloque l'accès au niveau supérieur. Cette hypothèse doit être signalée dans le résultat et l'export, et ne constitue pas un fait administratif constaté. La dispense à 50 ans autorise uniquement l'avancement concerné sans examen; les changements de grade ultérieurs nécessitent la réussite de l'examen. Pour distinguer une date vide (condition supposée remplie) d'un examen jamais réussi, prévoir une option explicite « Examen non réussi / non présenté » (proposition d'interface à valider), mutuellement exclusive avec une date de réussite. Voir examen_promotion.md.

## Contrôles supplémentaires des dates (15 décembre 2026)

Contrôles bloquants dans le formulaire et sur le serveur pour le calcul et les exports, portant sur les dates saisies avant report mensuel. La nomination provisoire / l’engagement doit être strictement postérieur à la naissance. Une erreur rouge sous le champ signale une date d’entrée invalide à la sortie du champ (ou lors de la validation du formulaire), ou immédiatement une réduction hors de l’intervalle entier 0–12 mois. La validation des champs date et leurs bornes sont différées pendant la saisie afin de permettre la saisie du jour, du mois et de l’année sans interruption ; la date de début de carrière calculée reste vide tant que l’erreur persiste. Chaque date invalide est signalée sous le champ concerné. En cas de tentative de calcul avec une erreur, un message récapitulatif est affiché et le focus revient au premier champ invalide ; la saisie des dates reste libre jusqu'à la sortie du champ. Les mêmes contrôles s'appliquent aux employés (engagement, début de carrière, examen de carrière).

- Toute date renseignée d'examen ou de formation doit être strictement postérieure à la nomination définitive / au début de carrière, y compris le deuxième examen de promotion.
- Si les deux dates sont renseignées, le deuxième examen doit être strictement postérieur au premier ; les 30 jours de formation doivent être accomplis strictement après les 12 jours (ou le cycle de management public en A1).
- Pour chaque période déclarée, le début doit être strictement postérieur à la naissance et la fin strictement antérieure à la nomination provisoire / à l'engagement. La période automatique n'est pas concernée.
- Les dates facultatives restent facultatives ; l'absence de date antérieure ne rend pas obligatoire sa saisie. Les règles de projection sont inchangées.

## Propositions techniques à confirmer
- Date de nomination définitive : ajout de la durée nette en mois calendaires à la nomination provisoire, toujours le premier du mois. La date calculée est donc également le premier du mois.
- C2bis transport : aucun champ distinct de rang utile demandé; pour la simulation, supposer le rang utile satisfait lorsque la date du deuxième examen est renseignée (hypothèse à confirmer et signaler).

## Bonification d'ancienneté
Trois champs par période : employeur, date de début, date de fin. Nombre de périodes libre. Interdire les chevauchements entre périodes déclarées et toute période dépassant la nomination provisoire. Bloquer le calcul en cas d'erreur. Ajouter automatiquement la période du service provisoire (nomination provisoire → nomination définitive), non modifiable directement. Afficher les dates retenues, la durée de chaque période, le total en années/mois et la date de début fictif de la carrière. Voir [bonification_anciennete.md](bonification_anciennete.md).

Aucun dossier nominatif ne doit être enregistré dans GitHub.

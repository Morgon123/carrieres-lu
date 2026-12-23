# Formulaire individuel

## Champs confirmés le 14 décembre 2026
- Nom, prénom ou pseudonyme : facultatif (affichage « Simulation sans nom » à défaut). Date de naissance et date de nomination provisoire : obligatoires. La nomination provisoire doit impérativement être le premier d'un mois; une autre date est une erreur bloquante.
- Réduction du service provisoire : facultative, nombre entier compris entre 0 et 12 mois inclus, 0 par défaut. Toute valeur hors limites ou non entière est une erreur bloquante.
- Durée normale du service provisoire : choix 24 ou 36 mois (24 par défaut proposé).
- Date de réussite de l'examen de promotion, si applicable : facultative.
- Date de réussite du deuxième examen de promotion : champ facultatif réservé à C2bis transport. Si vide, aucun accès au niveau supérieur (grade 7 maximum sous réserve des autres conditions).
- Date d'accomplissement des 12 jours de formation continue (cycle de management public pour les fonctionnaires A1 hors Enseignement) : facultative.
- Date d'accomplissement des 30 jours de formation continue : facultative.
- Nomination définitive : calculée à partir de la nomination provisoire, de la durée normale du service provisoire et de sa réduction.
- Groupe de traitement et sous-groupe de traitement : sélectionner le groupe puis un sous-groupe parmi les options correspondantes de data/sous_groupes.csv. Le sous-groupe est conservé dans les données individuelles et affiché dans le résultat et l'export Excel. Pour A1, A2, B1, C1 et C2, le sous-groupe partage la grille et les seuils de sa carrière ; A1 Enseignement exige la formation continue ordinaire à la place du cycle de management public. Pour C2bis, le sous-groupe détermine la carrière. La sélection du sous-groupe est proposée comme obligatoire pour éviter une identification statutaire incomplète.

## Interprétation des dates facultatives
Une date facultative renseignée est utilisée après report de sa prise d'effet au premier jour du mois suivant si elle n'est pas déjà le premier jour du mois. Conserver la date originale et la date d'effet. Appliquer ce principe aux examens et formations, y compris au deuxième examen transport. Sauf pour ce deuxième examen, si elle est vide, la condition est supposée remplie à la première date où elle est nécessaire. Le deuxième examen transport vide bloque l'accès au niveau supérieur. Cette hypothèse doit être signalée dans le résultat et l'export, et ne constitue pas un fait administratif constaté. La dispense à 50 ans autorise uniquement l'avancement concerné sans examen; les changements de grade ultérieurs nécessitent la réussite de l'examen. Pour distinguer une date vide (condition supposée remplie) d'un examen jamais réussi, prévoir une option explicite « Examen non réussi / non présenté » (proposition d'interface à valider), mutuellement exclusive avec une date de réussite. Voir examen_promotion.md.

## Contrôles supplémentaires des dates (15 décembre 2026)

Contrôles bloquants sur le serveur lors de chaque pression sur « Calculer la carrière » et pour les exports, portant sur les dates saisies avant report mensuel. Le formulaire HTML autorise la soumission même si des champs sont invalides : le serveur recueille toutes les erreurs en une seule passe, renvoie la réponse HTTP 422 et affiche un récapitulatif explicite et un message sous chaque champ concerné. Les valeurs sont conservées. Aucun contrôle JavaScript ne peut annuler la soumission ; aucune borne dynamique ni validation en cours de frappe pour les dates. La réduction hors limites conserve son avertissement immédiat. Les champs date partiellement saisis signalés par le navigateur sont transmis comme tels au serveur. Les URL des fichiers JS/CSS sont versionnées selon leur contenu. La nomination provisoire / l’engagement doit être strictement postérieur à la naissance et correspondre au premier jour du mois ; la réduction doit être un entier de 0 à 12 mois. Les mêmes contrôles s'appliquent aux employés (engagement, début de carrière, examen de carrière).

- Toute date renseignée d'examen ou de formation doit être strictement postérieure à la nomination définitive / au début de carrière, y compris le deuxième examen de promotion.
- Si les deux dates sont renseignées, le deuxième examen doit être strictement postérieur au premier ; les 30 jours de formation doivent être accomplis strictement après les 12 jours (ou le cycle de management public pour les fonctionnaires A1 hors Enseignement).
- Pour chaque période déclarée, le début doit être strictement postérieur à la naissance et la fin au plus tard à la nomination provisoire / à l'engagement (Q01, version Rust 0.2.4 ; décompte semi-ouvert). La période automatique n'est pas concernée.
- Les dates d’admission réglementaire aux examens ne sont pas contrôlées (Q08 confirmé le 23.12.2026). Les 30 jours de formation sont un total, incluant les 12 jours (management public inclus, Q09).
- Les dates facultatives restent facultatives ; l'absence de date antérieure ne rend pas obligatoire sa saisie. Les règles de projection sont inchangées.

## Propositions techniques à confirmer
- Date de nomination définitive : ajout de la durée nette en mois calendaires à la nomination provisoire, toujours le premier du mois. La date calculée est donc également le premier du mois.
- C2bis transport : aucun champ distinct de rang utile demandé; pour la simulation, supposer le rang utile satisfait lorsque la date du deuxième examen est renseignée (Q10 confirmé le 23.12.2026 ; hypothèse signalée).

## Bonification d'ancienneté
Trois champs par période : employeur facultatif (affichage « Période n » à défaut), date de début et date de fin obligatoires. Maximum 100 périodes. Interdire les chevauchements entre périodes déclarées, les dates inversées et toute période dont la fin est postérieure à la nomination provisoire / à l’engagement ; l’égalité est acceptée dans la version Rust 0.2.4 (Q01). Bloquer le calcul en cas d'erreur. Ajouter automatiquement la période du service provisoire (nomination provisoire → nomination définitive), non modifiable directement. Afficher les dates retenues, la durée de chaque période, le total en années/mois et la date de début fictif de la carrière. Voir [bonification_anciennete.md](bonification_anciennete.md).

Aucun dossier nominatif ne doit être enregistré dans GitHub.

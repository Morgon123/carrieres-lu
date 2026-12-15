# Règles de calcul

## Principes
Six groupes et sept carrières : C2bis distingue transport et municipal; les autres sous-groupes partagent leur grille et les seuils de progression, avec une exception de nature de formation et d’avancement pour A1 Enseignement. Le moteur utilise carriere_id, obtenu par la correspondance dans sous_groupes.csv. Deux échelons de référence distincts : service provisoire et base du traitement initial. La progression en échelon repose sur une règle commune confirmée par l'utilisateur (voir avancement_echelon.md). Les avancements et promotions utilisent les paramètres de chaque carrière et transition.

## Conditions transcrites
- Au niveau général : seuils de 3, 6, et le cas échéant 9 ans après la nomination définitive; délai minimal d'un an entre deux avancements en grade.
- Examen de promotion au deuxième avancement général : B1 (grade 9), C1 et C2bis (grade 6), C2 (grade 4). Dispense à 50 ans pour un dernier avancement sans examen, pas une dispense générale ni un blocage définitif si l'examen est réussi ultérieurement. Voir examen_promotion.md.
- Accès au niveau supérieur : 3 ans après le dernier avancement général et au plus tôt 12 ans après nomination; au moins 12 jours de formation. A1 hors Enseignement : cycle de management public ; A1 Enseignement et autres : formation continue (règle métier confirmée le 15.12.2026). Transport : deuxième examen réussi et classement en rang utile en plus.
- Promotion intermédiaire au niveau supérieur (B1 et transport) : 3 ans après la promotion précédente.
- Dernière promotion : 3 ans après la promotion précédente, au plus tôt 20 ans après nomination, au moins 30 journées de formation continue.
- Exception A1 Enseignement (art. 37 de la loi du 26.07.2023) : tous les changements de grade sont des avancements en traitement. Les grades 15 et 16 sont accessibles à 12 et 20 ans, avec les formations requises et un délai général minimal de 12 mois entre avancements, sans délai de promotion de 36 mois.
- Ces paramètres expriment les conditions figurant dans les sources, pas encore les dates d'effet ni une décision automatique.

## Service provisoire
Durée indiquée pour toutes les carrières : 24 mois à tâche complète; 36 mois à 50 % ou 75 %. Réduction maximale d'un an selon les conditions propres aux groupes : activité professionnelle pertinente, 1 mois pour 4 mois d'activité, périodes inférieures à 4 mois non prises en compte; A1/A2 : stage judiciaire ou diplôme universitaire supplémentaire pertinent; C1/C2/C2bis : volontariat à l'Armée d'au moins 36 mois. Les conditions de formation et modalités exactes de cumul, calcul et réduction restent à préciser. Pour les deux carrières C2bis, l'utilisateur confirme le grade 3, le quatrième échelon (153 points) pour le service provisoire et le troisième échelon (146 points) comme base du traitement initial. La substitution du grade 4 pour certains agents de transport est ignorée; aucune variante liée au diplôme pour le traitement initial municipal n'est retenue. Voir les corrections documentées dans points_a_clarifier.md.

## Saisie individuelle et projection (confirmé le 14 décembre 2026)
Voir [formulaire.md](formulaire.md). La nomination définitive est calculée à partir de la nomination provisoire et de la réduction saisie en mois entiers (0 à 12 inclus, 0 par défaut; toute valeur hors limites ou non entière bloque le calcul). Les dates d'examen et de formation sont facultatives : si renseignées, leur prise d'effet est le premier jour du mois suivant lorsque la date saisie n'est pas déjà le premier du mois; sinon conserver la date saisie. Si non renseignées, supposer la condition remplie au moment requis et signaler cette hypothèse, sauf pour le deuxième examen transport dont l'absence de date bloque l'accès au niveau supérieur. La date d'effet de l'avancement ou de la promotion ne peut précéder aucune des conditions cumulatives applicables. La nomination provisoire doit être le premier du mois; la nomination définitive l'est donc également. La durée normale du service provisoire est choisie par l'utilisateur (24 ou 36 mois); soustraire la réduction de 0 à 12 mois.

## Report des dates (confirmé le 14 décembre 2026)
Conserver le premier du mois calendaire; toute autre date est reportée au premier du mois suivant. Même résultat pour les périodes computables, examens, formations et conditions d'âge ordinaires, avec bases légales distinctes. Pas de calendrier des jours ouvrables. La nomination provisoire et l'engagement restent saisis au premier du mois. Exception expresse : supplément à 55 ans au premier du mois suivant l'anniversaire, même si celui-ci tombe un premier du mois.

## Examen de promotion et dispense à 50 ans (confirmé le 14 décembre 2026)
Voir [examen_promotion.md](examen_promotion.md). L'avancement soumis à l'examen peut intervenir dès que les conditions d'ancienneté sont réunies et que l'examen a pris effet OU que le 50e anniversaire, reporté au premier du mois suivant s'il ne tombe pas un premier du mois, est atteint. Sans réussite de l'examen, aucun changement de grade ultérieur; progression ordinaire en échelon maintenue dans le grade. En B1, accès au grade 10 à la plus tardive des trois dates : grade 9 + 12 mois, nomination définitive + 108 mois, prise d'effet de l'examen. La dispense ne remplace jamais l'examen pour la suite de la carrière.

## Bonification d'ancienneté (confirmée le 14 décembre 2026)
Voir [bonification_anciennete.md](bonification_anciennete.md). Reporter chaque date de début et fin au premier du mois suivant si elle n'est pas déjà le premier. Calculer la différence en mois entiers, nulle pour des dates identiques. Ajouter automatiquement la période du service provisoire. Sommer les mois et les déduire de la nomination définitive pour obtenir la date de début fictif de la carrière. Interdire les chevauchements entre périodes déclarées et les périodes dépassant la nomination provisoire; contrôler les dates originales avant report. La nomination définitive et le début fictif sont toujours le premier du mois. Voir la convention technique de frontière dans la spécification dédiée.

## Avancement en échelon et computation fictive (confirmé le 14 décembre 2026)
Voir [avancement_echelon.md](avancement_echelon.md). Début fictif au grade et échelon de base du traitement initial, premier avancement après 12 mois, puis tous les 24 mois. Tout avancement en échelon dû exactement à la nomination définitive est acquis à cette date, mais inscrit distinctement dans le développement de la carrière, après la ligne de nomination définitive, avec le classement avant puis après cet avancement. Conserver l'échéance en cours à la nomination définitive, à l'avancement en grade ou à la promotion, sauf blocage au dernier échelon. En cas de blocage, attendre un changement de grade conduisant à un échelon non terminal; nouvelle échéance 24 mois après ce changement. Le classement en grade de destination et l'ordre des événements simultanés sont décrits dans avancement_grade.md.

## Classement en cas d'avancement ou de promotion (confirmé le 14 décembre 2026)
Voir [avancement_grade.md](avancement_grade.md). Hors dernier échelon : prendre l'échelon suivant du grade d'origine puis le premier échelon strictement supérieur du grade de destination. Au dernier échelon : prendre le premier échelon strictement supérieur du grade de destination puis l'échelon suivant de ce grade. En simultanéité, simuler les deux ordres et retenir le plus favorable; à égalité, changement de grade avant échelon. Inscrire les deux événements distinctement à la même date dans le développement de la carrière et l'export, dans l'ordre retenu. Plafonnement confirmé : si aucun échelon supplémentaire n'existe dans le grade de destination, conserver le dernier échelon, sans dépasser la grille.

## Deuxième examen de promotion — C2bis transport
Champ de date propre à cette carrière. Sans date, ne pas promouvoir au grade 7bis; poursuivre les avancements en échelon du grade 7 jusqu'au dernier (304 points), sous réserve de la réussite du premier examen permettant d'accéder au grade 7. Avec date, appliquer le report au premier du mois suivant sauf si déjà le premier, et les autres conditions cumulatives. Aucun champ distinct de rang utile demandé : pour la simulation, le rang utile est supposé satisfait avec la date renseignée (hypothèse à confirmer et afficher).

## Fin de la simulation et périmètre V1
Pas de limite d'âge. Continuer jusqu'au dernier échelon du dernier grade accessible, y compris si un examen non réussi bloque la suite. Terminer lorsque ni changement de grade ni avancement en échelon futur n'est possible; indiquer la raison de l'arrêt (plafond de carrière ou examen manquant). Une projection peut dépasser l'âge de retraite; ne pas la présenter comme durée réelle d'activité. Pas d'interruptions de carrière en V1. Reporter l'ajout d'un premier accessoire de traitement après validation du moteur de base.

## Accessoires de traitement (inventaire, hors grille et hors V1 initiale)
Majoration pour poste à responsabilités particulières : A1 37, A2 34, B1 32, C1 27, C2 22, transport 27, municipal 22 points, sous conditions.
Autres accessoires mentionnés : A1 doctorat 20 points; B1 brevet de maîtrise/BTS 10 points les cinq premières années de service puis 15, et professions de santé 15; transport astreinte 22 et conduite 7; municipal astreinte 12, risque 22, police judiciaire 10; C2 supplément de 7 points plafonné au seuil de 150 points pour un traitement de base inférieur à 150. Conditions et caractère pensionnable/non pensionnable à reprendre avant implémentation; le périmètre des accessoires reste à valider.

## Fiche de définition d'une règle
Identifiant, champ d'application, base légale et validité, données nécessaires, conditions cumulatives ou alternatives, méthode et date d'effet, priorité des événements simultanés, exceptions, cas pratiques attendus et statut de validation.

## À définir
Modalités restantes des conditions de promotion (notamment rang utile), autres cas particuliers. Interruptions exclues de V1; accessoires différés. Ne jamais présenter une promotion conditionnelle comme un droit acquis. Signaler toute donnée ou règle manquante.

Sources : A1.pdf et CARR.pdf fournis par l'utilisateur; aucune vérification législative indépendante. Voir [points à clarifier](points_a_clarifier.md).

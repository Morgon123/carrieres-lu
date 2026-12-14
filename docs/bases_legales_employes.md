# Bases légales — employés communaux

## Sources et périmètre

RGD modifié du 28 juillet 2017 déterminant le régime et les indemnités des employés communaux, **consolidation au 01.08.2026**, 29 pages, communiqué par l'utilisateur le 14.12.2026. [Legilux](https://legilux.public.lu/eli/etat/leg/rgd/2017/07/28/a680/consolide/20260801). Voir également [audit des fonctionnaires](bases_legales_fonctionnaires.md) et [spécification employés](employes_communaux.md).

Contrôle documentaire sur cette consolidation; actualité au-delà de cette date non vérifiée. Le catalogue `data/regles_references.csv` utilise E_* pour les règles communes aux cinq carrières employées, et les identifiants E_A1 à E_C2 pour les règles spécifiques. Les anciennes lignes génériques du contrôle des fonctionnaires restent propres à ce régime. Audit initial suivi de la correction du délai minimal (art. 22 (2)); le moteur commun applique désormais les paramètres CSV corrigés. Les champs de validité restent vides (date de consolidation distincte de l'entrée en vigueur de chaque disposition).

## Règles générales

| Règle | Disposition | Page | Contrôle |
|---|---|---|---|
| Champ, engagement contractuel | Art. 1er, 2, 4 | 2-3 | Communes, syndicats, établissements publics; engagement par conseil communal |
| Indemnité de base | Art. 15-17 | 6 | Grille indiciaire, proratisation hors calcul des points |
| Admission et classement | Art. 18-19 | 6 | Diplômes et emplois, dérogations individuelles non modélisés |
| Rémunération initiale | Art. 20 (1) | 6 | Troisième échelon première année, quatrième deuxième année |
| Initiation | Art. 20 (3) | 6-7 | Deux premières années depuis l'entrée en vigueur du CDI |
| Réduction | Art. 20 (5) | 7 | Renvoi aux conditions et modalités de réduction du service provisoire des fonctionnaires; 0-12 mois saisis, admissibilité non calculée |
| Début de carrière, bonification | Art. 21 (1), art. 5 du RGD traitements | 7 | Dès fin de période art. 20 (1), bonification d'office intégrale; début de carrière remplace nomination définitive |
| Échelon de computation | Art. 21 (2) | 7 | Troisième échelon |
| Date fictive, périodes, contrôles | Art. 21 (1) et renvoi art. 5 | 7 | Méthode de calcul et conventions communes aux fonctionnaires |
| Délai minimal entre avancements | Art. 22 (2) | 7 | Un an entre deux changements de grade, désormais appliqué aux 12 transitions concernées |
| Années de grade | Art. 22 (3), art. 42 | 7, 12-13 | Bons et loyaux services depuis début de carrière; congés et interruptions non modélisés |
| Classement | Art. 23 al. 1-2 | 7 | Même rédaction de principe que l'art. 8 (2) du RGD traitements; algorithme précis = interprétation métier |
| Conservation de l'ancienneté d'échelon | Art. 23 al. 3 | 7 | Sauf ancien dernier échelon, le cas échéant allongé |
| Dates | Art. 14, art. 26 | 5, 8 | Textes distincts; report calendaire confirmé par l'utilisateur le 14.12.2026 : conserver le premier, sinon premier du mois suivant. Saisie de l'engagement limitée au premier du mois |
| Avancements en échelon | Art. 1er, art. 21, art. 23; art. 7 RGD traitements | 2, 7 | Cadence un an puis deux ans appliquée par assimilation et concordante avec les fiches; renvoi précis à confirmer |
| Examen | Art. 38 | 11 | Admission après trois ans depuis début de carrière; organisation et nombre de tentatives non vérifiés par moteur |
| Supplément 55 ans | Art. 35 | 10-11 | Conditions propres aux employés confirmées, cf. ci-dessous |

## Grilles et avancements

| Carrière | Article | Niveau général | Niveau supérieur | Seuils en années depuis début de carrière | Conditions |
|---|---|---|---|---|---|
| E_A1 | 43 (2) | 12, 13, 14 | 15 | 4, 7, 20 | 30 jours pour 15 |
| E_A2 | 44 (2) | 10, 11, 12 | 13 | 4, 7, 20 | 30 jours pour 13 |
| E_B1 | 45 (2) | 7, 8, 9, 10 | 11, 12 | 4, 7, 11, 19, 25 | Examen à partir de 9, 12 jours pour 11, 30 jours au total pour 12 |
| E_C1 | 46 (2) | 4, 5, 6 | 7bis | 4, 7, 19 | Examen à partir de 6, 30 jours pour 7bis |
| E_C2 | 47 | 2, 3, 4 | 5 | 3, 6, 19 | Examen à partir de 4, 30 jours pour 5 |

17 transitions : seuils, grades, formation et principe de l'examen correspondent. Art. 22 (2) impose en plus un délai minimal d'un an entre deux avancements. Les 12 transitions autres que le premier changement de grade de chacune des cinq carrières comportent désormais 12 mois depuis l'avancement précédent. Pour B1/C1/C2, l'examen est requis à partir du second avancement et pour les suivants, sauf dispense du second; le blocage après dispense est actuellement assuré par le moteur, même si les flags CSV des transitions ultérieures ne portent pas tous cette exigence. Les rendre explicites serait utile pour la traçabilité. Les équivalences et dispenses de formation sont traitées comme conditions acquises, sans validation administrative.

Les 239 valeurs de points de 22 grilles d'employés ont été comparées à l'annexe I (p. 23) et aux allongements : **aucun écart**. B1 grade 12 échelon 10 = 435 (art. 45); C1 grade 6 échelon 13 = 279 et grade 7bis échelon 13 = 317 (annexe I); C2 grade 5 échelon 12 = 259 (art. 47). Les plafonds normaux sont 530, 470, 435, 317 et 259.

## Dispense de l'examen

Art. 45 (2), 46 (2), 47 : second avancement autorisé sans examen lorsque l'employé est âgé de 50 ans au moins et a accompli au moins 8 années de grade depuis le début de carrière. Le moteur applique ces deux seuils et bloque les changements de grade suivants sans réussite ultérieure. Le report de l'anniversaire suit la convention calendaire confirmée le 14.12.2026 : conserver le premier du mois, sinon reporter au premier du mois suivant. Le texte de l'art. 26 vise le premier jour ouvrable; l'application administrative confirmée ne nécessite pas de calendrier ouvrable. Le supplément à 55 ans reste distinct.

## Supplément à 55 ans

Art. 35 (p. 10-11) : dernier grade accessible compte tenu des conditions d'examen, au moins 20 ans depuis le début de carrière, effet à partir du premier du mois suivant le 55e anniversaire. Montant positif = maximum de ce grade, allongements compris, moins indemnité actuelle. Examen réussi sauf absence d'examen obligatoire ou dispense légale. L'assimilation de la dispense pour second avancement à une dispense au sens de l'art. 35 reste à confirmer; plafonds correspondants dans l'hypothèse actuelle : B1 338, C1 279, C2 224. Si réussite ultérieure de l'examen, le moteur réévalue le dernier grade accessible à la date considérée; cessation temporaire du supplément si le grade final supérieur n'est pas encore atteint = interprétation à confirmer. Art. 35 confirme les principes de l'algorithme communiqué antérieurement.

## Points hors périmètre et réserves

- Art. 19 : classement dérogatoire; art. 24 : changement de groupe ou sous-groupe, reconstitution et comparaison; art. 27 : réengagement; art. 28 (3) : maintien des droits et suppléments en cas de changement de statut.
- Art. 28 (2) : supplément au début de carrière sous 150 points; autres accessoires (art. 29-34, 36, 50-51) non intégrés.
- Art. 43 (1) d) : sous-groupe A1 à attributions particulières non sélectionnable. Enseignement, régimes transitoires, D1 et droits historiques exclus.
- Art. 39 : cessation d'indemnité lors de cessation de fonctions; le programme projette jusqu'au plafond sans limite d'âge, non le montant juridiquement dû après cessation.
- Conditions de recrutement, appréciation professionnelle, décisions, diplômes et pièces justificatives non vérifiés.

## Suite

Correction du délai minimal implémentée dans les données : 12 mois depuis le dernier avancement en grade (art. 22 (2)), y compris en cas d'examen tardif ou de formation tardive. Tests des cinq carrières, du retard B1/C1/C2, de la réussite après dispense et de la formation tardive B1. Les autres paramètres et le calendrier des échelons restent inchangés. Aucun délai supplémentaire de trois ans n'est imposé aux employés. Afficher la référence art. 35 dans les fiches employées lors de la mise à jour des références à l'écran.

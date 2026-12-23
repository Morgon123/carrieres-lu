# Employés communaux — régime actuel

Extension demandée le 14 décembre 2026. Source : CARREC.pdf, sections 2.1, 2.2, 2.3, 2.4 et 2.6. Le PDF n'est pas publié. Contrôle juridique complémentaire effectué sur le RGD modifié du 28.07.2017, consolidation au 01.08.2026 : voir [bases légales des employés](bases_legales_employes.md). D1 (régime transitoire) et le maintien de l'accès au grade 14 de certains employés A2 en service au 1er septembre 2017 sont exclus.

## Identifiants et terminologie

Les carrières E_A1, E_A2, E_B1, E_C1 et E_C2 et leurs sous-groupes E_... sont distincts des référentiels des fonctionnaires. Chaque groupe comprend les trois sous-groupes administratif, technique (scientifique et technique en A1/A2) et éducatif et psycho-social ; A1, A2 et B1 proposent également Enseignement. Le choix du statut est contrôlé côté serveur et filtre les choix dans le formulaire. Les codes internes d'événements restent stables; les libellés de l'interface et des exports sont adaptés (engagement, période d'initiation, début de carrière, examen de carrière, avancement, fiche et groupe d'indemnité).

## Grilles et échéances

| Groupe | Grades dans l'ordre | Délais (années depuis début de carrière) | Conditions |
|---|---|---|---|
| A1 | 12, 13, 14, 15 | 4, 7, 20 | grade 15 : 30 jours |
| A2 | 10, 11, 12, 13 | 4, 7, 20 | grade 13 : 30 jours |
| B1 | 7, 8, 9, 10, 11, 12 | 4, 7, 11, 19, 25 | grade 9 : examen; 11 : 12 jours; 12 : 30 jours |
| C1 | 4, 5, 6, 7bis | 4, 7, 19 | grade 6 : examen; 7bis : 30 jours |
| C2 | 2, 3, 4, 5 | 3, 6, 19 | grade 4 : examen; 5 : 30 jours |

22 grades, 239 échelons, 17 transitions. Plafonds : A1 530, A2 470, B1 435, C1 317, C2 259 points. L'art. 22 (2) du RGD employés impose un an entre deux avancements en grade. Le CSV applique un délai de 12 mois à chacune des 12 transitions suivant le premier avancement des cinq carrières. La date retenue est la plus tardive des échéances applicables : seuil depuis début de carrière, dernier avancement + 12 mois, examen ou dispense, formation. Un examen tardif ne peut pas débloquer plusieurs changements de grade le même jour. Le calendrier des échelons reste inchangé.

## Règles partagées et particularités

Même computation fictive à partir de l'échelon 3, même bonification, mêmes avancements en échelon et classements lors d'un changement de grade, même convention de report des dates, même absence d'interruptions et de limite d'âge. La période d'initiation est fixée à 24 mois conformément au PDF; réduction manuelle 0 à 12 mois, y compris pour l’enseignement (Q06 confirmé le 23.12.2026). Un engagement doit prendre effet le premier du mois selon la convention générale de simulation. Échelon 3 la première année d'initiation, échelon 4 la deuxième, si celle-ci existe après réduction; ces événements ne figurent pas dans le tableau de développement, comme le service provisoire des fonctionnaires.

Dispense d'examen de carrière en B1, C1 et C2 : date la plus tardive entre le 50e anniversaire (conservé si premier du mois, sinon reporté au premier du mois suivant) et huit ans depuis le début de carrière. Sans examen réussi, le dernier avancement est respectivement aux grades 9, 6 et 4. Une réussite ultérieure débloque la progression sous réserve des conditions ordinaires et du minimum de 12 mois depuis le dernier avancement en grade. Date d'examen ou de formation vide = condition supposée remplie à la première date utile, comme pour les fonctionnaires.

## Accessoires et limites

Le supplément personnel à 55 ans suit la règle spécifique des employés communiquée par l'utilisateur : au moins 20 ans de service depuis le début de carrière, effet au premier du mois suivant le 55e anniversaire, classement au dernier grade accessible compte tenu des conditions d'examen. L'examen doit être réussi ou faire l'objet d'une dispense prévue, sauf si aucun examen n'est requis. Le supplément correspond à la différence positive entre le dernier échelon du grade accessible (allongements compris) et l'indemnité actuelle. Base réglementaire confirmée : art. 35 du RGD employés. La dispense du second avancement à 50 ans ne suffit pas pour le supplément (confirmation métier du 14.12.2026). Une réussite ultérieure ouvre le droit seulement au dernier grade statutaire et sous réserve des autres conditions. Les références du RGD des fonctionnaires ne sont pas présentées comme base juridique des employés. Le +7 points mentionné à l'initiation en C2 et les autres accessoires du PDF sont hors périmètre, conformément au choix antérieur de ne gérer que le supplément à 55 ans. L'application n'établit pas l'admissibilité des diplômes ni le droit à une réduction d'initiation.

Le contrôle des grilles et des conditions réglementaires est effectué (voir audit). La validation pratique a commencé avec les fiches A1 et B1; les autres groupes restent à vérifier.

## Enseignement musical
Les sous-groupes E_A1_ENSEIGNEMENT, E_A2_ENSEIGNEMENT et E_B1_ENSEIGNEMENT partagent les grilles, seuils et formations des groupes ordinaires. L’art. 95 de la loi du 26.07.2023 ne prévoit aucun examen de carrière, y compris en B1 ; aucune dispense à 50 ans et aucun examen pour le supplément personnel (art. 90). Le délai de 12 mois est conservé comme convention, l’art. 77 (2) ne le prescrivant pas expressément. Voir [audit spécifique](bases_legales_enseignement.md).

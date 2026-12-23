# Supplément de traitement personnel à 55 ans

Base communiquée par l'utilisateur : RGD du 28.07.2017, art. 26 (8); RGD du 25.03.2022, extension aux agents de transport avec effet au 01.05.2022. Pas de vérification législative indépendante.

## Règles
- Effet au premier du mois suivant le 55e anniversaire, y compris si le jour de naissance est un premier du mois.
- Au dernier ou à l'avant-dernier grade, cible = dernier échelon du dernier grade statutaire de la carrière; à l'antépénultième grade, cible = dernier échelon de l'avant-dernier grade. Différence positive entre cible et traitement de base actuel. Aucun supplément aux autres grades sauf exception transport.
- Recalculer le montant à chaque événement; le montant peut augmenter lors du passage de l'antépénultième à l'avant-dernier grade, puisque la cible change. Ne pas modifier le classement ou les échéances ordinaires.
- Examen de promotion réussi si requis, sauf dispense légale ou réglementaire. Interprétation métier confirmée le 14.12.2026 : la dispense du second avancement à 50 ans ne dispense pas de la réussite de l'examen pour le supplément, même en cas de classement à l'antépénultième grade. Une réussite ultérieure ouvre le droit dès sa prise d'effet si toutes les autres conditions sont réunies. Une date d'examen laissée vide reste supposée remplie selon la convention générale de projection; les autres dispenses légales ne sont pas modélisées.
- C2bis transport : grade 7bis cible 332 (dernier échelon du grade 8 allongé); grades 8 et 8bis cible 339 (dernier échelon effectif du grade 8bis). Au grade 7, cible 320 (grade 7bis), à partir de la plus tardive des dates suivantes : effet des 55 ans, nomination définitive + 12 ans, formation 12 jours (si renseignée), accès au grade 7. **Décision du 23.12.2026 (Q11)** : la borne historique du 01.05.2022 est supprimée dans la version Rust 0.2.4, qui projette les règles au 01.08.2026 à toutes les dates saisies ; une reconstitution historique reste hors périmètre. Formation non renseignée supposée accomplie et signalée. Ne pas exiger le deuxième examen pour cette exception. Le droit au grade 7 ne dépend pas du fait que l'agent sera promu ultérieurement : même si une date future de deuxième examen est renseignée, verser le supplément sur la base de 320 points tant que l'agent remplit les conditions et demeure au grade 7. À l'accès au grade 7bis, remplacer ce supplément par celui calculé sur la base de 332 points, sans cumul ni suppression rétroactive.
- Affichage : colonne Primes en points, vide si zéro. Ligne distincte « 55 ans » si le supplément prend effet à l'âge requis; si la dernière condition indépendante est remplie plus tard, ligne « Conditions du supplément remplies ». À date identique, conserver l'ordre du moteur de base puis afficher la prise d'effet indépendante du supplément. La colonne Date accueille ces événements. Une condition peut prendre effet après la dernière progression de base, notamment pour le grade 7 transport.
- Fiche : les montants sont des états successifs et non des sommes cumulées. Les points restent ceux du traitement de base.

## Employés communaux
Base réglementaire confirmée : art. 35 du RGD modifié du 28.07.2017 déterminant le régime et les indemnités des employés communaux (consolidation au 01.08.2026, p. 10-11). Voir [audit employés](bases_legales_employes.md).
- Conditions cumulatives : âge de 55 ans (premier du mois suivant l'anniversaire), 240 mois depuis le début de carrière, classement au dernier grade accessible compte tenu des conditions d'examen. Ni l'avant-dernier ni l'antépénultième grade ne donnent droit au supplément en tant que tels.
- Examen de carrière réussi, dispense légale, ou absence d'examen obligatoire. La date vide conserve la convention de simulation d'examen supposé réussi.
- La dispense à 50 ans ne donne aucun droit au supplément. Avec examen réussi, ou absence d'examen obligatoire, le plafond est celui du dernier grade statutaire (A1 530, A2 470, B1 435, C1 317, C2 259).
- Montant = différence positive entre le dernier échelon de ce grade, allongements compris, et l'indemnité actuelle.
- Après une réussite ultérieure de l'examen, aucun supplément tant que l'employé n'est pas classé au dernier grade statutaire et ne remplit pas les autres conditions. Aucun droit rétroactif au titre du grade atteint grâce à la dispense à 50 ans. Interprétation confirmée le 14.12.2026.
- À la date des 20 ans de service, un événement indépendant est ajouté si le droit prend effet. Le calcul du traitement de base ne change pas.
Voir [employés communaux](employes_communaux.md).

## Périmètre
Les allongements spécifiques aux médecins A1 (575/594), D1 agents pompiers dirigeants (âge 50), fonctions dirigeantes de l'art. 15 ne sont pas modélisés dans les grilles actuelles; aucune simulation spéciale de ces situations. Les grades de fin de carrière utilisés sont uniquement ceux des sept carrières existantes. A1 Enseignement (professeur de conservatoire) utilise les mêmes plafonds de 530 et 560 points selon l’art. 47 (6) de la loi du 26.07.2023. Les autres accessoires ne sont pas implémentés.

## Tests
Exemple B1 de la section 11.12.1 fourni par l'utilisateur : 60, 75, 60, 45, 15, puis 0 points. Trois fiches B1 de référence déjà utilisées pour le traitement de base : contrôle des primes à 55 ans. Tests des deux variantes transport, passage du grade 7 avec supplément au grade 7bis après réussite tardive du deuxième examen (y compris formation accomplie après 55 ans), dispense et simultanéité.

Employés A1, A2 et B1 Enseignement : art. 90 de la loi du 26.07.2023, dernier grade et 20 ans depuis le début de carrière, âge 55 ans. Aucun examen de carrière requis, même en B1. Cibles 530, 470 et 435 points respectivement.

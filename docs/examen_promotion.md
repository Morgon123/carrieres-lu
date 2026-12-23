# Examen de promotion et dispense à 50 ans

Règle B1 confirmée par l'utilisateur le 14 décembre 2026; application analogue aux autres carrières soumises à la dispense déduite du principe du dernier avancement sans examen (à confirmer si particularité). Aucune vérification législative indépendante.

## Dates et conditions
- Date d'effet de la réussite : date de réussite si premier du mois, sinon premier du mois suivant.
- Date d'effet de la dispense : conserver la date du 50e anniversaire si elle est le premier du mois, sinon reporter au premier du mois suivant (application administrative confirmée le 14.12.2026). Pour les employés, respecter en outre les huit ans depuis le début de carrière. Le supplément à 55 ans conserve sa règle distincte du mois suivant l'anniversaire.
- L'avancement concerné requiert les conditions ordinaires d'ancienneté et de délai depuis l'avancement précédent, ainsi que l'une des deux conditions alternatives : réussite de l'examen ou dispense. Retenir la première date admissible entre examen et dispense, sans avancer avant les autres conditions cumulatives.
- La dispense ne vaut pas réussite de l'examen, y compris pour le supplément à 55 ans (confirmation métier du 14.12.2026). Après cet avancement, aucun changement de grade tant que l'examen n'est pas réussi. Les avancements ordinaires en échelon continuent jusqu'au dernier échelon du grade.
- Une réussite ultérieure lève ce blocage sans modifier rétroactivement la date de l'avancement obtenu par dispense. Les délais ordinaires se calculent à partir de la date réelle de l'avancement précédent.

## B1
Grade 8 → 9 : nomination définitive + 72 mois; grade 8 + 12 mois; examen ou dispense à 50 ans.
Grade 9 → 10 : nomination définitive + 108 mois; grade 9 + 12 mois; examen réussi (pas de dispense pour cette transition). Les trois conditions sont cumulatives. Le CSV avancements.csv porte explicitement cette exigence.

## Saisie
La date vide signifie, conformément à la règle de projection déjà confirmée, examen supposé réussi au moment requis. Pour représenter un examen jamais réussi, proposer une option explicite et distincte « Examen non réussi / non présenté ». Date et option sont mutuellement exclusives. États proposés : réussite présumée, réussite datée, absence de réussite. Proposition d'interface à valider.

## Deuxième examen — C2bis transport
Contrairement au premier examen, une date vide signifie que l'accès au niveau supérieur est bloqué. Continuer jusqu'au dernier échelon du grade 7 si les autres conditions permettent d'y accéder. Si la date est renseignée, appliquer le report de date et les conditions cumulatives de la promotion au grade 7bis. Le rang utile est présumé satisfait avec une date renseignée pour la simulation (réussite du deuxième examen = rang utile, Q10 confirmé le 23.12.2026 ; aucun champ distinct). L’admission aux examens n’est pas contrôlée par le logiciel (Q08), sans modifier les contrôles chronologiques convenus.

## Cas pratiques
Nomination définitive 2025-01-01, grade 8 au 2028-01-01, anniversaire des 50 ans 2032-06-15 :
- Date d'examen vide : réussite supposée, grade 9 au 2031-01-01; grade 10 au 2034-01-01.
- Examen jamais réussi : grade 9 au 2032-07-01; aucun grade 10.
- Examen réussi 2033-09-15 : grade 9 au 2032-07-01; examen effectif 2033-10-01; grade 10 au 2034-01-01.
- Examen réussi 2035-02-10 : grade 9 au 2032-07-01; grade 10 au 2035-03-01.
- Examen réussi 2031-04-15 : grade 9 au 2031-05-01 (avant dispense); grade 10 au 2034-01-01.
- Si l'âge de dispense est atteint avant les seuils ordinaires, ne pas avancer avant que ces seuils soient remplis.

Statut : règles implémentées; premiers tests automatisés réussis. Les hypothèses signalées restent à valider.

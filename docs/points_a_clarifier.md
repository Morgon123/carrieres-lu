# Points à clarifier

Les données sont transcrites de A1.pdf et CARR.pdf sans vérification législative indépendante. Ne pas résoudre les contradictions par hypothèse.

## Points résolus le 14 décembre 2026 — confirmation de l'utilisateur
- Agent municipal : la grille indiciaire est correcte; les mentions contradictoires dans le texte de la p. 109 sont erronées. Même règle de départ que les autres carrières : service provisoire au quatrième échelon du grade 3 (153 points), base du traitement initial au troisième échelon (146 points), sans variante liée au diplôme.
- Agent de transport : ignorer la substitution du grade 4 mentionnée à la p. 107, ce cas n'existant plus en pratique selon l'utilisateur. Conserver uniquement la grille commençant au grade 3.
- Plafonnement du classement : si l'échelon supplémentaire n'existe pas dans le grade de destination, conserver le dernier échelon. Les deux cas C2bis et leurs variantes simultanées sont résolus (avancement_grade.md).
- Ces corrections constituent les paramètres métier retenus pour le projet, sans vérification législative indépendante.

- Durée normale du service provisoire : choix 24 ou 36 mois.
- C2bis transport : date du deuxième examen facultative; si vide, grade 7 maximum (sous réserve des autres conditions), avec progression jusqu'au dernier échelon.
- Fin de simulation au dernier échelon du dernier grade accessible, sans limite d'âge. Interruptions exclues; premier accessoire après validation du moteur.

## Autres questions
- Dispense d'examen à 50 ans et reprise de progression après réussite ultérieure confirmées en B1; voir examen_promotion.md. Application analogue aux autres carrières soumises à l'examen déduite du principe du dernier avancement sans examen, à confirmer si particularité. Option de saisie « examen non réussi / non présenté » proposée pour distinguer l'absence de réussite de la date vide supposée remplie.
- Dates facultatives : prise d'effet au premier du mois suivant sauf si la date est déjà un premier du mois (confirmé). Le report calendaire uniforme est confirmé le 14.12.2026, y compris pour la dispense à 50 ans; le supplément à 55 ans conserve son effet au mois suivant l'anniversaire. Cumul confirmé le 23.12.2026 : 30 jours au total, y compris les 12 jours et le cycle de management public (Q09). Le rang utile transport est présumé satisfait si date du deuxième examen renseignée (Q10), sans champ distinct. Les décisions administratives ne sont pas contrôlées.
- Avancement en échelon : progression et blocage au dernier échelon confirmés (voir avancement_echelon.md). Classement après avancement/promotion et choix de l'ordre simultané confirmés (avancement_grade.md). Plafonnement confirmé. L'échelon dû à la date même de nomination définitive est acquis mais inscrit séparément après la nomination dans le développement de carrière; même principe de lignes distinctes pour changement de grade et échelon simultanés, selon l'ordre retenu. Si une future grille ne comporte aucun échelon strictement supérieur dès la recherche initiale, la règle applicable devra être précisée.
- Bonification : chevauchements interdits; aucune période déclarée après la nomination provisoire; nomination provisoire obligatoirement le premier du mois (confirmé). Convention technique proposée : fin égale au début de la période suivante autorisée, sans double comptage. Voir bonification_anciennete.md.
- Date de référence du jeu de données confirmée : 01.08.2026 quelle que soit la date saisie (Q11). L’actualité et les renvois précis de certaines sources restent à vérifier; voir le registre de l’audit 0.2.4.

- Supplément à 55 ans : confirmé le 14.12.2026 pour les deux statuts, la dispense du second avancement à 50 ans ne remplace pas la réussite de l'examen requis. Correction intégrée; les autres dispenses légales restent hors périmètre.

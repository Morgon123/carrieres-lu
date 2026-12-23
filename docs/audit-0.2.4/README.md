# Carrières LU — audit juridique et métier 0.2.4

**État : chantier ouvert, décisions métier du 23.12.2026 intégrées, essais indépendants des parcours ordinaires, cas ciblés et 1 530 combinaisons.** La version 0.2.3 ayant reçu la correction d'export PDF est conservée au commit `873c5d4d2465ed2f28720d98968abb64c8d66865` sur `audit/rust-0.2.3`. La recette manuelle de sauvegarde et restauration demeure à effectuer. Le chantier 0.2.4 conserve l'interface, le format des coffres et le périmètre de simulation. Il ne valide ni une décision administrative individuelle ni la mise en paiement d'une rémunération.

## Méthode de contrôle

1. Délimiter les dispositions pertinentes, leurs versions et les exceptions.
2. Relire le texte de la disposition et distinguer règle explicite, interprétation métier et convention de simulation.
3. Établir des valeurs et dates attendues par transcription des tableaux ou calcul manuel, avant de les comparer au moteur Rust.
4. Ajouter des tests de régression indépendants et conserver le contrôle de parité avec Python.
5. Pour chaque incertitude, conserver l'état « à clarifier » et la raison. Ne pas modifier le résultat sur une simple supposition.

Le [catalogue](../../data/references_legales.csv) et les [correspondances](../../data/regles_references.csv) constituent le registre des références existant (115 références et 442 lignes de correspondance au départ). L'[inventaire](inventaire.csv) classe les 69 identifiants de règle du catalogue dans les étapes de l'audit, sans changer les statuts juridiques historiques. Un identifiant peut couvrir plusieurs dispositions, plusieurs carrières et des hypothèses différentes. « TESTE » indique qu'une tranche du comportement implémenté a passé les assertions indiquées, sans certification de toute disposition associée. « TESTE_PARTIEL » signale précisément une vérification encore incomplète. Les phases 8 à 10 recoupent les phases précédentes : exceptions et allongements, enseignement, combinaisons et hors périmètre. Les tests de grilles couvrent déjà certains points des phases 8 et 9.

| Phase | Objet | État après le lot de décisions du 23.12.2026 |
|---|---|---|
| 1 | Admission, durée, réduction et fin du service ou de l'initiation | Cas ordinaires testés ; réduction individuelle non déterminée |
| 2 | Bonification et début fictif | Cas ordinaires et frontière de saisie contrôlés (Q01) |
| 3 | Classement initial et grilles | Grilles des parcours proposés contrôlées ; cas dérogatoires à distinguer |
| 4 | Avancement en échelon | Cadence, continuité et reprise après maximum testées ; renvoi juridique E à documenter |
| 5 | Avancement en grade et classement | 34 parcours ordinaires, 542 classements et 1 530 combinaisons vérifiés ; 493 comparaisons de simultanéité et 40 témoins supplémentaires vérifiés en Rust |
| 6 | Examens, formation, report des dates | Décisions métier Q08–Q10 intégrées, combinaisons de dates et conditions testées |
| 7 | Âges de 50 et 55 ans | Exemples B1, employés et transport, puis combinaisons et ouverture tardive du supplément vérifiés ; Q11 supprime la borne historique |
| 8 | Allongements et fonctions particulières | Grilles vérifiées ; conditions et exclusions à revoir |
| 9 | Enseignement musical | Début, tableaux, parcours ordinaires et délais tardifs vérifiés sur texte publié et conventions ; actualité du texte à vérifier |
| 10 | Interactions, revue des limites et décision de diffusion | Interactions sélectionnées testées ; réserves documentaires, recette Windows et sauvegarde/restauration manuelle restent à faire |

## Corpus effectivement relu

Les quatre PDF Legilux communiqués les 14 et 15 décembre 2026 ont été retrouvés dans les documents de l'utilisateur et relus aux pages indiquées. Les circulaires sont des sources administratives complémentaires. La consultation directe des deux consolidations 2026 et du statut général par Legilux n'a pas permis de récupérer leur texte pendant ce contrôle. Il reste à vérifier la chaîne des actes modificateurs, en particulier après la consolidation du statut de 2024 et après la publication de la loi sur l'enseignement musical de 2023. Aucune affirmation d'exhaustivité au 1er août 2026 ne découle de ces seules versions.

| Code | Source | Dispositions effectivement relues |
|---|---|---|
| F | [RGD du 28 juillet 2017, traitements, consolidation au 01.08.2026](https://data.legilux.public.lu/filestore/eli/etat/leg/rgd/2017/07/28/a678/consolide/20260801/fr/pdf/eli-etat-leg-rgd-2017-07-28-a678-consolide-20260801-fr-pdf.pdf) | Art. 2, 4-8 (p. 3-5), 10-13 (p. 5-13), 26 (8) (p. 21), 35 (1)-(2) (p. 25), annexe B (p. 38) |
| E | [RGD du 28 juillet 2017, employés, consolidation au 01.08.2026](https://legilux.public.lu/eli/etat/leg/rgd/2017/07/28/a680/consolide/20260801) | Art. 15-24 (p. 6-7), 35 et 38 (p. 10-11), 43-47 (p. 12-15), annexe I (p. 23) |
| S | [Statut général du 24 décembre 1985, consolidation au 04.08.2024](https://legilux.public.lu/eli/etat/leg/loi/1985/12/24/n3/consolide/20240804) | Art. 4-5 (p. 10-11), 6bis et 7 (p. 12-15) |
| M | [Loi du 26 juillet 2023, enseignement musical, texte publié](https://legilux.public.lu/eli/etat/leg/loi/2023/07/26/a487/jo) | Art. 30-34, 36-37 (p. 12-14), 47 (6) (p. 17), 55 (1) (p. 20), 75-78 (p. 25-26), 90 (p. 29), 95 (4)-(6) (p. 30-32), annexe I (p. 38) |
| C20 | [Circulaire 3757 du 8 janvier 2020](https://maint.gouvernement.lu/dam-assets/circulaires/2020/janvier-juin/3757.pdf) | P. 3 à 6, réforme de la bonification et rémunération provisoire |
| C23 | [Circulaire 2023-091 du 20 juillet 2023](https://maint.gouvernement.lu/dam-assets/circulaires/2023/2023-091.pdf) | P. 1, condition relative à l'accomplissement de la formation, réduction du service provisoire |

Le [RGD du 14 août 2017](https://legilux.public.lu/eli/etat/leg/rgd/2017/08/14/a767/jo) est déjà recensé dans le projet. Sa version consolidée communiquée auparavant n'a pas été retrouvée lors de cette tranche. Ne pas assimiler le texte publié en 2017 à une consolidation applicable en 2026. C23 confirme la condition de formation ajoutée au 01.07.2023 ; les articles 2 à 5 et 9 restent à relire dans leur version applicable, sans élargir pour autant le calcul à l'admissibilité de la réduction.

## Phase 1 — Service provisoire, initiation et réduction

| Règle | Base | Attente vérifiée ou réserve |
|---|---|---|
| Service provisoire ordinaire | S art. 4 (1), 5 | Deux ans à tâche complète, trois ans pour les postes à 50 % ou 75 %, minima un et deux ans. Projection de l'échéance après réduction saisie. |
| Début de carrière employé | E art. 20 (1), (3), (5), 21 (1) ; M art. 75-76 | 24 mois à partir du CDI avant réduction, 12 mois au minimum dans le modèle. Pas de durée ordinaire de 36 mois pour l'employé. |
| Rémunération de base provisoire | F art. 35 (1) ; M art. 55 (1) ; E art. 20 (1) ; M art. 75 (1) | Échelon 4 pour le fonctionnaire ; échelon 3 la première année et échelon 4 la deuxième pour l'employé. Ce dernier événement ne doit pas être dupliqué si début de carrière à douze mois. |
| Réduction saisie en mois entiers | S art. 4 (1) ; E art. 20 (5) ; M art. 75 (3) ; C23 | 0 à 12 mois. C'est uniquement la durée d'une réduction déjà admise. La formation et les droits individuels ne sont pas vérifiés par le calculateur. |
| Nomination définitive | S art. 5 | Échéance sans interruption sous réserve d'admission définitive ; suspension, prolongation, exception, dispense et échec exclus de la simulation. |
| Premier du mois | F art. 6 (1), M art. 32 (1) ; références E | Restriction de saisie confirmée historiquement, non prescription générale du premier du mois. Ne pas présenter un refus de saisie comme une impossibilité juridique. |

### Exemple indépendant (B1, administration générale)

Entrée le 01.09.2026. L'annexe F/E donne au grade 7 : échelon 3 = 194, échelon 4 = 203, échelon 5 = 212.

| Statut | Durée normale | Réduction | Début de carrière / nomination définitive | Bonification automatique | Classement acquis ce jour |
|---|---:|---:|---|---:|---|
| F | 24 mois | 0 | 01.09.2028 | 24 mois | G7/E4, 203 |
| F | 36 mois | 0 | 01.09.2029 | 36 mois | G7/E5, 212 |
| F | 36 mois | 12 | 01.09.2028 | 24 mois | G7/E4, 203 |
| F | 24 mois | 12 | 01.09.2027 | 12 mois | G7/E4, 203 |
| E | 24 mois | 6 | 01.03.2028 | 18 mois | G7/E4, 203 |
| E | 24 mois | 12 | 01.09.2027 | 12 mois | G7/E4, 203 |

La ligne précédant un avancement en échelon concomitant conserve l'échelon antérieur ; le classement acquis ce jour tient compte de la deuxième ligne. Les tests contrôlent le détail des événements, y compris les rémunérations de base durant l'initiation.

## Phase 2 — Bonification

F art. 5 (1)-(2), M art. 31 (1)-(2), E art. 21 (1), M art. 76 (1) : les périodes de travail éligibles à temps complet ou partiel antérieures au début de carrière sont retenues intégralement, avec report des dates non situées au premier du mois et calcul en mois entiers. C20 précise notamment l'intégration du service provisoire. Le logiciel suppose que les périodes saisies sont computables et documentées ; il ne valide pas les pièces justificatives, n'applique pas l'ancienne pondération et ne calcule pas la régularité des décisions. La date de début fictif est une construction du modèle.

Exemple transcrit de la spécification métier, contrôle par calcul manuel :

| Début | Fin | Début retenu | Fin retenue | Mois |
|---|---|---|---|---:|
| 15.03.2018 | 20.08.2020 | 01.04.2018 | 01.09.2020 | 29 |
| 01.02.2021 | 12.06.2022 | 01.02.2021 | 01.07.2022 | 17 |
| 05.12.2024 | 31.12.2024 | 01.01.2025 | 01.01.2025 | 0 |
| 01.01.2025 | 01.01.2027 (fin exclusive du service) | 01.01.2025 | 01.01.2027 | 24 |

Total 70 mois ; début fictif 01.03.2021. Avec réduction du service de six mois, nomination définitive 01.07.2026 et total 64 mois, même début fictif. B1 : échéances fictives G7/E3 (194) le 01.03.2021, E4 (203) le 01.03.2022, E5 (212) le 01.03.2024, E6 (221) le 01.03.2026. À la nomination définitive du 01.01.2027 : G7/E6, puis E7 (230) le 01.03.2028.

Les essais vérifient le passage d'année, le 29 février, les durées nulles après report, le tri des périodes, deux périodes successives et le refus d'un chevauchement sur les dates originales. La frontière spécifique « fin déclarée = date d'entrée » a été confirmée le 23.12.2026 (Q01) : date de fin au plus tard à la nomination provisoire ou à l'engagement. Le début de la période doit toujours précéder la date d'entrée. Le 31.08.2026 et le 01.09.2026 donnent la même fin retenue (01.09.2026) et le même nombre de mois lorsque l'entrée a lieu le 01.09.2026 ; la période automatique ne crée aucun double comptage. Le 02.09.2026 reste interdit. Le formulaire de l'ancienne version Python demeure inchangé ; son moteur de calcul acceptait déjà cette borne inclusive.

## Phase 3 — Classement initial et données indiciaires

Les valeurs attendues de `rust-desktop/tests/legal/grilles.rs` sont transcrites des annexes F/E/M et des exceptions de grade, indépendamment de `data/echelons.csv`. Les tests comparent les **61 grilles, 681 valeurs** du catalogue partagé et les chaînes de grades des 34 sous-groupes. Une comparaison supplémentaire des quatre parcours de l'enseignement musical est effectuée avec les valeurs de l'annexe M. Les allongements C1, C2, transport et employés (435, 317, 259) sont testés. Pour la suite de l'audit, les allongements de certaines fonctions particulières A1 ne doivent pas être généralisés à tout A1 ; la pertinence pour le supplément à 55 ans est à contrôler séparément.

F art. 4, M art. 30 et 76 (2)-(3), E art. 21 (2) : échelon 3 comme base ordinaire de la computation. Les tests vérifient le grade et l'échelon effectifs pour chaque sous-groupe. Les variantes transport-receveur et transport-mécanicien (grade 4 substitué, F art. 12 (5) 1°), les grades dérogatoires et les fonctions particulières non proposées restent hors de ce périmètre. Les règles propres au supplément sous 150 points, aux accessoires, aux régimes transitoires, au changement de statut et à la reconstitution de carrière doivent rester signalées comme limites.

Une note recopiée dans trois liens du catalogue (employés enseignement A1, A2, B1) citait le numéro d'article 20 dans l'explication du début de carrière. Elle a été alignée sur les articles 75-76 de la loi spécifique ; les identifiants et les textes de référence étaient déjà corrects. Le renvoi des mêmes trois parcours au statut général pour la réduction a également été précisé (Q06). Aucun résultat de calcul n'est modifié par ces corrections documentaires.

## Phases 4 à 9 — contrôles indépendants supplémentaires

Après la revue en lecture seule et les réponses de l'utilisateur du 23.12.2026, le lot ci-dessous a été intégré d'un bloc. Les décisions métier portent sur la simulation, non sur la preuve d'un droit individuel.

| Contrôle | Attentes et couverture |
|---|---|
| Progression en échelon et ancienneté | Échéance conservée après changement hors maximum, suspendue au maximum, reprise à 24 mois après reclassement non terminal. Exemple A1 : avancement et échelon le 01.09.2031, G13/E5 395 puis G13/E6 410 (égalité des deux ordres). |
| Avancements en grade | 34 parcours avec dates ordinaires transcrites des seuils F art. 12, E art. 43-47 et M art. 37/95, sans déduire les attentes des CSV. Toutes les dates sont comptées depuis le début de carrière. |
| Classement | 542 classements possibles dans les 49 transitions de grade du catalogue, comparés aux grilles transcrites et à la méthode confirmée, y compris les plafonds et allongements. |
| Examens | Dates de réussite avant trois ans acceptées pour employés, sous réserve des validations chronologiques existantes. Cas B1 F/E : dispense au second avancement, blocage ensuite, réussite tardive avec reprise non rétroactive. |
| Formation | Les 30 jours incluent les 12 jours (Q09), management public compris. B1 enseignement : les 12 et 30 jours acquis en janvier 2054 prennent effet le 01.02.2054 ; grade 11 à cette date, grade 12 le 01.02.2055 (intervalle minimal d'un an). Comparaison A1 ordinaire (36 mois) et enseignement (12 mois) lorsque la formation retarde le précédent changement. |
| Supplément personnel | Exemple B1 de référence : 60, 75, 60, 45, 15, puis 0 points ; employés des 18 sous-groupes : dernier grade, 20 ans depuis le début de carrière, plafonds et recalcul ; trois cas transport avant mai 2022, conditions cumulatives inchangées. |

### Q11 — exemple de la seule nouvelle modification du calcul des montants

Agent de transport né le 15.06.1960, entré le 01.09.2000, nommé définitivement le 01.09.2002. Douze ans de service acquis le 01.09.2014. Les autres conditions sont présumées remplies ; le deuxième examen n'est pas renseigné. Au 01.07.2015, effet des 55 ans, G7/E9 = 248 points ; supplément = 320 − 248 = **72 points**. Dans la version précédente, le seuil historique du 01.05.2022 retardait ce droit simulé. Le nouveau calcul ne contient plus cette borne ; il ne prétend pas appliquer le droit historique de 2015. Si les 12 jours sont accomplis le 15.02.2017, prise d'effet au 01.03.2017 (G7/E10, 257 points, supplément de 63 points). Si le deuxième examen est ensuite réussi le 15.02.2018, accès au grade 7bis le 01.03.2018, rang utile présumé et supplément de 52 points (332 − 280).

La parité avec le moteur Python figé est contrôlée sans le modifier : les 374 résultats de carrière de base restent identiques. Pour 372 fiches, égalité intégrale. Pour deux fiches transport (scénarios C2bis_TRANSPORT-1 et -9), seules les lignes indépendamment attendues ci-dessous remplacent les anciennes lignes du supplément :
- Cas -1 : ouverture au 01.02.2020 au lieu du 01.05.2022, 48 points à 55 ans, 36 points dès l'échelon suivant au 01.02.2022.
- Cas -9 : ouverture au 01.07.2021 au lieu du 01.05.2022, 36 points (réussite de l'examen et accès au grade 7).
Toutes les autres lignes, conditions et données de ces deux fiches doivent également être identiques à la référence.

## Phase 10 — interactions des règles

Le lot suivant ne modifie **ni le moteur ni les données de référence**, uniquement les tests et l'inventaire. Le module `tests/legal/combinaisons.rs` compare le moteur à un calendrier attendu établi à partir de la spécification métier confirmée, aux grilles transcrites et à des assertions sur les événements. Les attentes ne sont pas obtenues par le moteur Python, par les CSV de transitions ni par les fonctions Rust de reclassement.

| Contrôle | Couverture observée |
|---|---:|
| Scénarios combinés (34 sous-groupes × 3 naissances × 3 profils d'ancienneté × 5 profils de conditions) | 1 530 |
| Événements de carrière et de computation contrôlés | 26 997 |
| Dates de contrôle du supplément (événements et seuils) | 26 718 |
| Changements de grade concomitants à un avancement en échelon | 648 |
| Égalité des résultats des deux ordres, changement de grade d'abord | 648 |
| Échelon concomitant sans effet au maximum de destination | 3 |
| Reprise de la cadence après maximum | 1 695 |
| Classement initial au maximum du grade | 510 |

Les profils combinent ancienneté nulle, 46 mois discontinus et 272 mois, périodes contiguës au service automatique, réductions de 0, 6 ou 12 mois, dates de naissance au premier du mois, au 29 février ou en milieu de mois, réussite présumée, précoce ou tardive, échec et dates de formation tardives. Les assertions portent sur chaque échelon, état indiciaire, changement de grade, ordre concomitant, motif de fin, ainsi que le supplément net en fin de journée à chaque événement et échéance pertinente (55 ans, 20 ans employés, examen et conditions transport). Les profils ne sont pas tous juridiquement réalisables dans une carrière réelle : il s'agit d'essais de la projection sans limite d'âge de départ à la retraite. Les 1 530 combinaisons sont des cas de test, pas 1 530 interprétations de droit distinctes.

Un cas manuel supplémentaire contrôle le supplément ouvert par la réussite tardive de l'examen : C1, naissance le 26.02.1969, entrée le 01.08.2008, réussite le 15.02.2025. Dispense à 50 ans, aucun supplément à 55 ans tant que l'examen n'est pas réussi. Le 01.03.2025, promotion G7bis/E9, 280 points, puis ouverture du supplément de **68 points** (348 − 280), sans rétroactivité.

Dans le premier lot de 1 530 scénarios combinés, les deux classements simultanés donnent toujours le même résultat final : ce lot ne suffisait donc pas à exercer le choix effectif « échelon d'abord ». Le lot ciblé ci-dessous traite cette lacune.

Résultat du lot : **16 tests indépendants réussis**, ainsi que les 374 comparaisons Python (374 carrières de base identiques, 372 fiches identiques et 2 écarts attendus Q11). Exécution sur les modules réels de calcul et de présentation Rust dans le projet de test réduit, sans compilation native Windows, ni recette de persistance ou d'export à ce stade. Aucune nouvelle question de calcul n'a été mise en évidence dans ces essais.

### Complément — choix de l'ordre des avancements simultanés

L'exemple B1 fourni par l'utilisateur montre pourquoi les 648 égalités du lot précédent ne suffisent pas. Une comparaison exhaustive des grilles (49 transitions, 542 échelons d'origine dont 49 derniers échelons sans biennale en attente) identifie **493 états théoriques** :

| Résultat des deux ordres | Nombre d'états |
|---|---:|
| Égalité (grade d'abord par convention) | 436 |
| Grade d'abord strictement plus favorable | 54 |
| Échelon d'abord strictement plus favorable | 3 |

Le test `simultaneous_grade_and_echelon_all_classifications` vérifie les quatre états intermédiaires et finaux des deux ordres pour chacun des 493 états, à partir des grilles transcrites. Pour les trois états où l'ordre échelon puis grade est préférable, le résultat est :

| Carrière | Départ | Destination | Grade puis échelon | Échelon puis grade |
|---|---|---|---:|---:|
| Transport | 7bis/E2 (210) | 8 | 230 | **239** |
| Transport | 7bis/E11 (300) | 8 | 320 | **332** |
| Transport | 8/E8 (266) | 8bis | 286 | **296** |

Deux exemples complets particulièrement importants (entrée 01.09.2026, nomination définitive 01.09.2028) :

- **B1 :** ancienneté antérieure de 10 ans, début fictif 01.09.2016. Le 01.09.2031, G7/E10 = 257 avant les deux événements : changement de grade G8/E9 = 275, puis biennale G8/E10 = **287**. L'ordre inverse donne 275.
- **Transport :** ancienneté antérieure de huit ans, début fictif 01.09.2018 ; deuxième examen le 01.09.2040, autres conditions présumées remplies. Le 01.09.2043, G7bis/E11 = 300 avant les deux événements : biennale G7bis/E12 = 310 puis promotion G8/E14 = **332**. L'ordre grade puis biennale ne donnerait que 320.

La recherche exploratoire sur le moteur Python figé (77 237 simulations avec anciennetés, durées, réductions et dates de conditions variées) a identifié 16 des 57 états inégaux effectivement atteints dans une carrière complète, dont le cas transport à 332 points. Les 16 témoins sont reproduits dans `simultaneous_unequal_orders_in_complete_careers`, soit **40 scénarios** répartis entre sous-groupes (39 où le grade d'abord gagne, un où l'échelon d'abord gagne). Ils ont été vérifiés sur le moteur Python de référence ; les assertions Rust vérifient indépendamment les dates, les deux classements, l'ordre retenu, la carrière complète et les suppléments. Les 41 autres états inégaux (dont les deux autres cas transport préférant l'échelon) n'ont pas été atteints dans cette recherche ; cela ne prouve pas leur impossibilité. Ils sont néanmoins couverts par le test élémentaire des deux classements.

Aucun changement de comportement du moteur ni du catalogue. Le workflow `rust-calculation-audit.yml` déclenche uniquement les tests indépendants du moteur, sans produire d'exécutable ni de publication. Le script `rust-desktop/scripts/test_calculation_audit.py` permet aussi de réexécuter la tranche légère localement avec les versions de dépendances du verrou de production. La nouvelle recette Rust a réussi sur [GitHub Actions, exécution 51349403704](https://github.com/Morgon123/carrieres-lu/actions/runs/51349403704), commit `e3276c2dad2c6ee39f4f73efe86ffca524866877` : **18 tests réussis, aucun échec**, dépendances conformes au verrou de production. Les deux exemples pivots ont donc exercé les deux choix effectifs du moteur. Il s'agit de la recette légère du moteur et non de la construction native Windows.

## Questions et réserves

| ID | Question / constat | Suite |
|---|---|---|
| Q01 | Date de fin déclarée égale à la date d'entrée. | **Résolue le 23.12.2026** : égalité autorisée, fin exclusive pour le décompte. Moteur et formulaire alignés sur la spécification métier et le moteur Python. Tests de frontière ajoutés pour les 34 sous-groupes. |
| Q02 | Conditions individuelles et procédure du RGD du 14.08.2017, notamment art. 9. | Retrouver la version applicable. Le calcul du droit individuel demeure hors périmètre. |
| Q03 | Art. 7 F et art. 33/76(4) M : rédaction du « deuxième échelon » alors que la computation débute au troisième. Le calendrier 12 mois puis 24 mois est la règle métier confirmée historiquement. | Distinguer interprétation du libellé et tests techniques ; contrôle du régime ordinaire E à poursuivre. |
| Q04 | Loi M du 26.07.2023 : modifications ultérieures éventuelles ; statut général S après août 2024. | Contrôle d'actualité des textes au 01.08.2026 encore nécessaire. |
| Q05 | Certaines fonctions et accessoires ne peuvent être déduits du seul sous-groupe. | Maintenir les exclusions visibles ; revoir lors des phases 8-10. |
| Q06 | Réduction de la période d'initiation, enseignement musical (M art. 75 (3)). | **Confirmée** : même règle de simulation que pour les employés ordinaires, 24 mois et réduction saisie de 0 à 12. Renvoi aux modalités individuelles à documenter (Q02). |
| Q07 | Délai minimal entre avancements des employés de l'enseignement musical (M art. 77 (2) et 95). | **Confirmé** : conserver 12 mois, convention de simulation faute de mention expresse dans cet article. |
| Q08 | Contrôle d'admission aux examens de promotion et de carrière (E art. 38 notamment). | **Confirmé** : ne pas ajouter de contrôle de délai d'admission. Conserver les validations chronologiques du formulaire ; admissibilité administrative hors périmètre. |
| Q09 | Cumul de formation continue. | **Confirmé** : 30 jours au total incluant les 12 jours, y compris cycle de management public. Aucune exigence supplémentaire de 30 jours après les 12. |
| Q10 | Deuxième examen et rang utile des agents de transport. | **Confirmé** : la réussite renseignée implique le rang utile pour la simulation, sans champ distinct et sans preuve administrative. |
| Q11 | Borne historique de l'extension du supplément grade 7 transport. | **Confirmé** : supprimer la condition 01.05.2022. Appliquer les règles au **01.08.2026** même aux dates de carrière antérieures. L'historique des réformes reste hors périmètre. |

## Exécuter les contrôles

Dans `rust-desktop` :

```sh
cargo test --locked --test legal_audit -- --nocapture
```

Un contrôle automatique vérifie les effectifs de liens et la présence de chaque identifiant dans l’inventaire. En complément, exécuter les tests de bibliothèque et la parité Python existante, la recette Slint et les vérifications PDF. Les 218 cas de durée/réduction/classement couvrent les 34 sous-groupes sélectionnables. Les cas de bonification et de validation ajoutent des frontières distinctes, notamment 34 scénarios Q01 ajoutés à l'oracle Python (374 scénarios au total), construits à partir du moteur de référence sans modifier son ancien formulaire. Les faits vérifiés ici ne valent pas validation officielle des carrières. Le lot modifie la borne de saisie des périodes (Q01) et supprime la borne historique du supplément transport (Q11). Les décisions Q06 à Q10 confirment les comportements déjà présents ; le moteur de base et le format du coffre restent inchangés. Les tests de ce lot et des combinaisons ont été exécutés sur les modules Rust réels de calcul, de présentation et de références dans un projet de test réduit, sans reconstruire Slint. La recette native Windows et les vérifications de sources Q02–Q04 restent à effectuer avant diffusion.

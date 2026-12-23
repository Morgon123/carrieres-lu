# Carrières LU — audit juridique et métier 0.2.4

**État : chantier ouvert, première tranche contrôlée, Q01 résolue.** La version 0.2.3 ayant reçu la correction d'export PDF est conservée au commit `873c5d4d2465ed2f28720d98968abb64c8d66865` sur `audit/rust-0.2.3`. La recette manuelle de sauvegarde et restauration demeure à effectuer. Le chantier 0.2.4 conserve l'interface, le format des coffres et le périmètre de simulation. Il ne valide ni une décision administrative individuelle ni la mise en paiement d'une rémunération.

## Méthode de contrôle

1. Délimiter les dispositions pertinentes, leurs versions et les exceptions.
2. Relire le texte de la disposition et distinguer règle explicite, interprétation métier et convention de simulation.
3. Établir des valeurs et dates attendues par transcription des tableaux ou calcul manuel, avant de les comparer au moteur Rust.
4. Ajouter des tests de régression indépendants et conserver le contrôle de parité avec Python.
5. Pour chaque incertitude, conserver l'état « à clarifier » et la raison. Ne pas modifier le résultat sur une simple supposition.

Le [catalogue](../../data/references_legales.csv) et les [correspondances](../../data/regles_references.csv) constituent le registre des références existant (115 références et 442 lignes de correspondance au départ). L'[inventaire](inventaire.csv) classe les 69 identifiants de règle du catalogue dans les étapes de l'audit, sans changer les statuts juridiques historiques. Un identifiant peut couvrir plusieurs dispositions, plusieurs carrières et des hypothèses différentes. « TESTE » indique qu'une tranche du comportement implémenté a passé les assertions indiquées, sans certification de toute disposition associée. « TESTE_PARTIEL » signale précisément une vérification encore incomplète. Les phases 8 à 10 recoupent les phases précédentes : exceptions et allongements, enseignement, combinaisons et hors périmètre. Les tests de grilles couvrent déjà certains points des phases 8 et 9.

| Phase | Objet | État au premier contrôle |
|---|---|---|
| 1 | Admission, durée, réduction et fin du service ou de l'initiation | Cas ordinaires testés ; réduction individuelle non déterminée |
| 2 | Bonification et début fictif | Cas ordinaires et frontière de saisie contrôlés (Q01) |
| 3 | Classement initial et grilles | Grilles des parcours proposés contrôlées ; cas dérogatoires à distinguer |
| 4 | Avancement en échelon | Premières échéances et concomitance au début contrôlées ; reste à traiter |
| 5 | Avancement en grade et classement | À traiter |
| 6 | Examens, formation, report des dates | À traiter |
| 7 | Âges de 50 et 55 ans | À traiter |
| 8 | Allongements et fonctions particulières | Grilles vérifiées ; conditions et exclusions à revoir |
| 9 | Enseignement musical | Début et tableaux vérifiés sur le texte publié ; autres règles à traiter |
| 10 | Interactions, revue des limites et décision de diffusion | À traiter |

## Corpus effectivement relu

Les quatre PDF Legilux communiqués les 14 et 15 décembre 2026 ont été retrouvés dans les documents de l'utilisateur et relus aux pages indiquées. Les circulaires sont des sources administratives complémentaires. La consultation directe des deux consolidations 2026 et du statut général par Legilux n'a pas permis de récupérer leur texte pendant ce contrôle. Il reste à vérifier la chaîne des actes modificateurs, en particulier après la consolidation du statut de 2024 et après la publication de la loi sur l'enseignement musical de 2023. Aucune affirmation d'exhaustivité au 1er août 2026 ne découle de ces seules versions.

| Code | Source | Dispositions effectivement relues |
|---|---|---|
| F | [RGD du 28 juillet 2017, traitements, consolidation au 01.08.2026](https://data.legilux.public.lu/filestore/eli/etat/leg/rgd/2017/07/28/a678/consolide/20260801/fr/pdf/eli-etat-leg-rgd-2017-07-28-a678-consolide-20260801-fr-pdf.pdf) | Art. 2, 4, 5, 6, 7, 8 (p. 3-5), 12 (5)-(6) (p. 10-11), 35 (1)-(2) (p. 25), annexe B (p. 38) |
| E | [RGD du 28 juillet 2017, employés, consolidation au 01.08.2026](https://legilux.public.lu/eli/etat/leg/rgd/2017/07/28/a680/consolide/20260801) | Art. 15-24 (p. 6-7), allongements art. 45 et 47 (p. 14-15), annexe I (p. 23) |
| S | [Statut général du 24 décembre 1985, consolidation au 04.08.2024](https://legilux.public.lu/eli/etat/leg/loi/1985/12/24/n3/consolide/20240804) | Art. 4-5, p. 10-11 |
| M | [Loi du 26 juillet 2023, enseignement musical, texte publié](https://legilux.public.lu/eli/etat/leg/loi/2023/07/26/a487/jo) | Art. 30-34, 36-37 (p. 12-13), 55 (1) (p. 20), 75-78 (p. 25-26), art. 95 (4)-(6) (renvois et p. 30-32), annexe I (p. 38) |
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

## Questions et réserves

| ID | Question / constat | Suite |
|---|---|---|
| Q01 | Date de fin déclarée égale à la date d'entrée. | **Résolue le 23.12.2026** : égalité autorisée, fin exclusive pour le décompte. Moteur et formulaire alignés sur la spécification métier et le moteur Python. Tests de frontière ajoutés pour les 34 sous-groupes. |
| Q02 | Conditions individuelles et procédure du RGD du 14.08.2017, notamment art. 9. | Retrouver la version applicable. Le calcul du droit individuel demeure hors périmètre. |
| Q03 | Art. 7 F et art. 33/76(4) M : rédaction du « deuxième échelon » alors que la computation débute au troisième. Le calendrier 12 mois puis 24 mois est la règle métier confirmée historiquement. | Distinguer interprétation du libellé et tests techniques ; contrôle du régime ordinaire E à poursuivre. |
| Q04 | Loi M du 26.07.2023 : modifications ultérieures éventuelles ; statut général S après août 2024. | Contrôle d'actualité des textes au 01.08.2026 encore nécessaire. |
| Q05 | Certaines fonctions et accessoires ne peuvent être déduits du seul sous-groupe. | Maintenir les exclusions visibles ; revoir lors des phases 8-10. |
| Q06 | M art. 75 (3) et E art. 20 (5) : vérifier les modalités et la limite de réduction pour les employés, notamment le renvoi M à l’art. 4 (4), al. 2, du statut général (exceptions et tempéraments), plutôt qu’au seul art. 4 (1). | Le modèle conserve les durées confirmées auparavant ; admissibilité individuelle et portée du renvoi à clarifier avec Q02. |

## Exécuter les contrôles

Dans `rust-desktop` :

```sh
cargo test --locked --test legal_audit -- --nocapture
```

Un contrôle automatique vérifie les effectifs de liens et la présence de chaque identifiant dans l’inventaire. En complément, exécuter les tests de bibliothèque et la parité Python existante, la recette Slint et les vérifications PDF. Les 218 cas de durée/réduction/classement couvrent les 34 sous-groupes sélectionnables. Les cas de bonification et de validation ajoutent des frontières distinctes, notamment 34 scénarios Q01 ajoutés à l'oracle Python (374 scénarios au total), construits à partir du moteur de référence sans modifier son ancien formulaire. Les faits vérifiés ici ne valent pas validation officielle des carrières. Seule la validation de la borne de fin des périodes a été modifiée (Q01) ; le calcul des mois et les autres règles restent inchangés.

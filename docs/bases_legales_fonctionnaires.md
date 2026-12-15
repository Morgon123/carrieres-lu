# Bases légales — fonctionnaires communaux

## Source et statut du contrôle

Règlement grand-ducal modifié du 28 juillet 2017 fixant le régime des traitements et les conditions et modalités d’avancement des fonctionnaires communaux, **version consolidée applicable au 1er août 2026**, PDF Legilux de 40 pages fourni par l'utilisateur le 14 décembre 2026.

[Version consolidée sur Legilux](https://data.legilux.public.lu/filestore/eli/etat/leg/rgd/2017/07/28/a678/consolide/20260801/fr/pdf/eli-etat-leg-rgd-2017-07-28-a678-consolide-20260801-fr-pdf.pdf)

La consolidation a une valeur documentaire, non juridique (p. 1). Contrôle documentaire des règles et des données du programme, pas validation administrative complète ni vérification indépendante des actes modificateurs. Les numéros de pages ci-dessous correspondent aux pages imprimées du PDF. Aucun changement de comportement du moteur dans cette étape. Les employés communaux relèvent d'un texte distinct, contrôlé séparément dans [l'audit des employés](bases_legales_employes.md).

Source complémentaire consultée le 14 décembre 2026 : [loi modifiée du 24 décembre 1985 fixant le statut général des fonctionnaires communaux, consolidation du 04.08.2024](https://legilux.public.lu/eli/etat/leg/loi/1985/12/24/n3/consolide/20240804), ci-après « statut général ». Les références aux articles du RGD demeurent distinctes de celles de la loi. L'actualité de ces versions au-delà de leurs dates de consolidation n'a pas été vérifiée indépendamment.

## Référentiels structurés

- `data/references_legales.csv` : identifiants stables de chaque disposition et lien vers la version consultée. Les champs de validité sont laissés vides volontairement : 01.08.2026 est la date de consolidation et non la date d'entrée en vigueur de chaque règle.
- `data/regles_references.csv` : liens des règles générales et des transitions (clé carrière + grade origine + destination) vers les dispositions. Périmètre fonctionnaires uniquement. Les identifiants hors transitions désignent des règles métier, non de nouvelles fonctions Python.
- Statuts : DIRECT = principe ou donnée explicitement énoncé; APPLICATION = conséquence opérationnelle du texte; INTERPRETATION = interprétation métier à documenter/confirmer; CONVENTION = choix de simulation ou de présentation; A_REVOIR = écart ou question à résoudre; BASE_NON_IDENTIFIEE = exigence implémentée dont la base précise n'est pas trouvée dans le texte; SOURCE_COMPLEMENTAIRE = autre texte nécessaire; HORS_PERIMETRE = disposition non implémentée; NON_APPLIQUE = ancienne règle exclue de la simulation actuelle. Une référence associée à une convention ne constitue pas sa validation juridique.

## Règles générales

| Règle / module | Disposition | Page | Contrôle |
|---|---|---|---|
| Champ, catégories et groupes | Art. 1er (1)-(3), art. 11 | 2, 6 | Administration générale, sept structures prises en charge |
| Sous-groupes, grades et niveaux | Art. 12 (1)-(6), art. 10 | 5-11 | Cf. tableau ci-dessous; fonctions particulières hors périmètre sauf transport et municipal |
| Traitement de base en points | Art. 2 (1), annexe B1 | 2, 38 | Points exacts; ni conversion en euros ni proratisation |
| Traitement de début de carrière et traitement initial | Art. 2 (2)-(3), art. 4 (1), art. 5 | 3-4 | Distinction entre échelon de référence et classement après bonification |
| Grade de computation | Art. 4 (2)-(3) | 3 | Premier grade du niveau général; règle particulière C2bis |
| Service provisoire, rémunération | Art. 35 (1) | 25 | Quatrième échelon |
| Service provisoire, durée et réduction maximale | Statut général, art. 4 (1) | 10 (loi) | 24 mois à tâche complète, 36 à 50/75 %; minima 12 et 24 mois; réduction maximale de 12 mois. Admissibilité à la réduction : RGD du 14.08.2017, art. 2 à 5; droit individuel non calculé | 
| Nomination définitive | Statut général, art. 5 | 11 (loi) | Effet à l'échéance du service provisoire sous réserve des conditions d'admission; pas de suspension ou prolongation dans le modèle | 
| Intervalle minimal entre avancements en grade | Statut général, art. 7 (4) | 15 (loi) | Un an minimum, délais réglementaires plus longs maintenus |
| Bonification | Art. 5 (1) | 4 | Périodes de travail complet/partiel bonifiées intégralement; mois entiers; période de service provisoire incluse en tant que période de travail avant nomination définitive |
| Dates des périodes | Art. 5 (2) | 4 | Report au premier du mois suivant si autre jour que le premier |
| Date fictive et contrôles | Art. 5 (1)-(2), art. 7 | 4-5 | Soustraction du total de mois à la nomination définitive, intervalles semi-ouverts et rejet des chevauchements : méthode de calcul, non formule explicite |
| Date d'entrée | Art. 6 (1) | 4 | Premier du mois imposé par notre formulaire; restriction de simulation, non obligation générale énoncée ici |
| Dates des avancements | Art. 6 (2) | 4 | Texte : exception du premier jour ouvrable. Application administrative confirmée : même report calendaire que l'art. 5 (2) |
| Premier avancement en échelon | Art. 7 | 4-5 | Après un an de service ou service computable |
| Avancements suivants | Art. 7 | 4-5 | Deux ans de bons et loyaux services; projection sans interruption |
| Classement lors d'avancement de grade | Art. 8 (2), al. 1-2 | 5 | Deux étapes distinctes selon dernier échelon atteint ou non; algorithme précis = interprétation métier, cf. avancement_grade.md |
| Ancienneté d'échelon | Art. 8 (2), al. 3 | 5 | Report si ancien échelon non terminal, allongements compris |
| Plafond et reprise d'échéance | Art. 7, art. 8 (2), grilles | 4-5, 38 | Pas d'échelon au-delà du dernier; absence d'accumulation au maximum; reprise après 24 mois dans un échelon non terminal selon règle de calcul |
| Simultanéité | Art. 7 et 8 (2) | 4-5 | Deux ordres et meilleur classement final; règle métier confirmée, non explicitement prescrite; ordre de présentation à la nomination définitive = convention |
| Avancement en traitement / promotion | Art. 8 (1), art. 10 | 5-6 | Termes et niveaux confirmés; promotion nécessite décision de l'autorité compétente |
| Années de grade | Art. 10, dernier alinéa | 6 | Depuis nomination définitive, sous réserve du statut général; interruptions exclues |
| Supplément personnel à 55 ans | Art. 26 (8) | 21 | Cf. détail ci-dessous |

## Carrières et conditions de progression

| Carrière | Article 12 | Pages | Niveau général | Niveau supérieur |
|---|---|---|---|---|
| A1 | (1) a)-c) | 6 | 12, 13, 14 | 15, 16 |
| A2 | (2) a)-c) | 8 | 10, 11, 12 | 13, 14 |
| B1 | (3) a)-c) | 8-9 | 7, 8, 9, 10 | 11, 12, 13 |
| C1 | (4) | 10 | 4, 5, 6 | 7bis, 8bis |
| C2bis transport | (5) 1° | 10-11 | 3, 5, 6, 7 | 7bis, 8, 8bis |
| C2bis municipal | (5) 2° | 11 | 3, 5, 6 | 7, 7bis |
| C2 | (6) | 11 | 2, 3, 4 | 5, 6 |

Les 32 transitions des fonctionnaires ont été rapprochées des dispositions ci-dessus. Seuils ordinaires de 36/72/108 mois selon la carrière, accès au niveau supérieur après au moins 144 mois, dernier grade au plus tôt après 240 mois. Promotions après au moins trois ans depuis le dernier changement de grade. A1 hors Enseignement : cycle de management public de douze jours (ou équivalent/dispense). A1 Enseignement : douze jours de formation continue, conformément à la règle métier du 15.12.2026. Autres groupes : douze jours de formation continue pour le premier grade supérieur, trente jours pour le dernier (ou équivalent/dispense). Le texte C2 parle de première nomination; dans notre carrière unique, les années de grade sont comptées depuis la nomination définitive selon l'art. 10.

B1, C1, C2, transport et municipal : réussite de l'examen obligatoire à partir du second avancement et pour les suivants; exception pour ce seul second avancement lorsque l'agent a au moins 50 ans. Transport : deuxième examen réussi et rang utile (renvoi à l'art. 85bis du RGD modifié du 20.12.1990), douze années au niveau général, formation et décision de promotion; nombre des emplois du niveau supérieur fixé par conseil communal. La date de deuxième examen renseignée ne prouve pas le rang utile. Une formation ou un examen présumés remplis dans une projection ne constituent pas une preuve de droit.

## Contrôle des tableaux indiciaires

Comparaison systématique de toutes les valeurs fonctionnaires de `data/echelons.csv` avec les tableaux p. 38 et les particularités art. 12 (5) 1° p. 11 : **442 valeurs sur 442 concordent, réparties en 39 grilles de grade**. Aucun écart détecté.

- Annexe B2 : C1 grade 6 échelon 13 = 279, C2 grade 6 échelon 13 = 275.
- Art. 12 (5) 1° : transport grade 7, échelons 13/14/15 = 284/293/304; grade 8, échelons 13/14 = 320/332; grade 8bis, échelon 13 = 339 à la place de 348.
- Les allongements particuliers A1 grade 16 (575, 594) ne sont pas inclus dans les grilles ordinaires.

## Supplément à 55 ans (art. 26 (8), p. 21)

Dernier ou avant-dernier grade : écart au dernier échelon du grade de fin de carrière; antépénultième grade : écart au dernier échelon de l'avant-dernier grade. Allongements applicables compris. À partir du premier du mois suivant le 55e anniversaire; montant recalculé lorsque le traitement évolue. Examen réussi sauf absence d'examen ou dispense légale/réglementaire.

Transport grade 7 : cible du dernier échelon du grade 7bis (320), sous réserve de douze années de service depuis nomination définitive et douze journées de formation. Grade 7bis : cible 332. Grade 8/8bis : cible 339. Référence historique 01.05.2022 fournie par l'utilisateur; à contrôler dans l'acte modificateur du 25.03.2022, la consolidation seule ne suffit pas à confirmer la date d'effet de l'extension. Ne pas supprimer le supplément grade 7 en raison d'une promotion future.

## Points à résoudre avant validation juridique complète

1. **Art. 6 (2) — interprétation métier confirmée le 14.12.2026** : conserver le premier jour calendaire du mois et reporter toute autre date au premier du mois suivant. Le texte prévoit le premier jour ouvrable; le moteur ne calcule pas de calendrier ouvrable selon l'application administrative confirmée par l'utilisateur. Les bases légales restent distinctes de l'art. 5 (2).
2. **Délai de 12 mois entre avancements en grade — résolu** : art. 7 (4) du statut général (« Le délai minimal entre deux avancements en grade est d’une année. »). Les délais supplémentaires des promotions découlent du RGD. L'art. 1er (4) du statut général n'étend pas l'art. 7 aux employés communaux; leur propre RGD confirme toutefois un délai minimal d'un an à son art. 22 (2), désormais appliqué dans le référentiel employés.
3. **Art. 8 (2)** : confirmer l'interprétation exacte du classement hors maximum (échelon d'origine augmenté puis recherche du premier supérieur), du plafonnement et de la simultanéité. Le texte ne détaille pas le choix du meilleur ordre.
4. **Dispense 50 ans** : art. 12 dit « âgé de cinquante ans au moins ». La prise d'effet suit le report calendaire confirmé : anniversaire un premier du mois conservé, sinon report au mois suivant. Cette règle est distincte du supplément à 55 ans, toujours dû au plus tôt le premier du mois suivant l'anniversaire. Interprétation métier confirmée le 14.12.2026 : la dispense du second avancement à 50 ans ne constitue pas une dispense de l'examen pour le supplément de l'art. 26 (8), même au grade antépénultième. Le droit ne peut s'ouvrir qu'à partir de la réussite effective de l'examen requis (date d'effet) si les autres conditions sont remplies. Les autres dispenses légales ne sont pas modélisées.
5. **Service provisoire — bases de calcul identifiées** : art. 4 (1) du statut général confirme les durées normales et minimales; art. 5 confirme l'effet de la nomination définitive à l'échéance du service provisoire. Le texte du RGD modifié du 14.08.2017 consolidé au 01.07.2023, communiqué par l'utilisateur, précise les conditions de réduction aux art. 2 à 5. Les conditions individuelles ne sont pas calculées. Les suspensions, prolongations et dispenses de stage (art. 4 (3)-(4) et cas spéciaux) ne sont pas simulées.
6. **Projection** : pas d'interruptions, pas de cessation de fonctions ni d'âge limite, pas de vérification des décisions de nomination, de promotion ou des certificats; ne pas assimiler la projection à un droit acquis. Le moteur simule les points à tâche complète, non le montant réellement payé.

## Dispositions non implémentées à ne pas confondre avec des erreurs des cas pris en charge

- Art. 12 (1)-(3) : sous-groupes à attributions particulières non disponibles (secrétaires, receveurs, médecins, fonctions dirigeantes et autres). Art. 12 (4) c) : agents pompiers et agents pompiers dirigeants non sélectionnables. Art. 26 (8) : pour les sapeurs-pompiers professionnels, seuil de 50 ans, non implémenté.
- Art. 12 (5) 1° : substitution du grade 4 aux agents de transport-receveurs/mécaniciens écartée sur indication de l'utilisateur (cas hors périmètre).
- Enseignement A1 : simulation ajoutée le 15.12.2026, par assimilation à la carrière A1 ordinaire selon la règle métier communiquée ; seul le type de formation de 12 jours diffère. L’art. 13 de la consolidation du 01.08.2026 ne contient plus de progression ordinaire A1 ; l’art. 12 (1) a) à c) est cité comme modèle, non comme base directe. Base juridique spécifique à confirmer. Les autres carrières de l’enseignement et les régimes transitoires restent hors périmètre. La prime spécifique de l’art. 23 (6 points après 15 ans) n’est pas incluse, comme les autres accessoires non implémentés.
- Art. 8 (3) : changement de sous-groupe et reconstitution ou classement plus favorable; art. 8 (4) : volontariat militaire dépassant trois ans pour premier avancement; art. 5 (3) : bonification d'un classement préalable inférieur en raison des conditions d'admission. Ces cas ne sont pas spécifiquement modélisés.
- Art. 5 (4), art. 14-15 et annexe B2 : médecine, postes à responsabilités et fonctions dirigeantes hors périmètre.
- Art. 26 (7) et art. 35 (2) : supplément sous 150 points, volontairement exclu des accessoires actuels. Art. 35 (4) : proratisation du service provisoire à temps partiel non calculée.
- Régimes historiques et transitoires non reconstruits; application des grilles et règles de la consolidation retenue à toutes les dates simulées.

Ce contrôle ne remplace ni les tests pratiques ni la vérification des textes complémentaires. Le catalogue ne sera affiché dans les fiches qu'après définition du mode de présentation et traitement des points ci-dessus.

## Apports complémentaires du statut général (consolidation 04.08.2024)

- Art. 3 (p. 8) : nomination provisoire par décision du conseil communal. Art. 4 (2) (p. 10) : entrée en fonction lors de la prestation de serment sauf date effective différente. La saisie limitée au premier du mois reste une convention du logiciel.
- Art. 7 (1) (p. 14) : promotions décidées par le conseil communal, avancements en traitement par le collège des bourgmestre et échevins; conditions professionnelles et morales et possibilité de suspension. Art. 7 (2)-(3) : examen et modalités réglementaires. Art. 7 (4) (p. 15) : intervalle minimal d'un an.
- Art. 6bis (1)-(2) (p. 12-13) : appréciation des performances au passage au niveau supérieur et pour les promotions suivantes; formations recommandées au niveau de performance 2 ne comptent pas pour les avancements. La projection présume les conditions non modélisées remplies; elle n'est pas une décision.
- Art. 22 (p. 20) : base de l'habilitation réglementaire des traitements des fonctionnaires et des rémunérations des employés.
- Art. 32 (8) (p. 29) : service à temps partiel considéré comme activité intégrale pour les avancements, promotions et admission à l'examen; traitement et accessoires proportionnels au degré de tâche. Le calcul en points à tâche complète ne calcule pas le traitement effectivement versé.
- Les règles de congé, suspension, cessation de fonctions et carrière atypique ne sont pas intégrées dans cette étape.

## Apports du RGD modifié du 14 août 2017 (Mémorial A 767)

Source : texte de la consolidation au 01.07.2023 communiqué par l'utilisateur le 14.12.2026; modifications des 12.09.2019 et 25.05.2023. [Publication initiale](https://legilux.public.lu/eli/etat/leg/rgd/2017/08/14/a767/jo). La version consolidée et l'abrogation formelle éventuelle de dispositions n'ont pas pu être vérifiées intégralement sur Legilux.

| Disposition | Objet | Incidence sur la simulation |
|---|---|---|
| Art. 1er | Champ d'application | Chapitre 2 applicable aux agents en service provisoire, y compris employés visés par le texte |
| Art. 2 | Changement de groupe, plafond, formation | 1 mois par 4 mois de service dans groupe initial, prorata du taux d'occupation; périodes inférieures à 4 mois exclues; plafond 12 mois; formation réalisable pendant le service provisoire |
| Art. 3 | A1/A2 | Stage judiciaire réussi ou diplôme universitaire supplémentaire pertinent : réduction maximale d'un an; activité correspondant à la formation universitaire : 1 mois par 4 mois |
| Art. 4 | B | Expérience pertinente : 1 mois par 4 mois, maximum 12 mois |
| Art. 5 | C et D | Expérience pertinente : mêmes conditions; volontariat à l'Armée d'au moins 36 mois : réduction d'un an |
| Art. 6-7 | Formation et examens | Programme individuel et examens adaptés, hors périmètre |
| Art. 8 | Ancienne bonification du privé à 50/100 % selon taux de tâche | Non appliquée au régime actuel, voir ci-dessous |
| Art. 9 | Procédure et justificatifs | Le texte fourni prévoit décision du conseil communal sous approbation ministérielle; maintien de cette procédure à vérifier séparément; le logiciel ne décide pas du droit |

Le calcul utilise une réduction déjà déterminée, saisie en mois entiers (0 à 12). Il ne qualifie pas les périodes ni les diplômes et ne décide pas de la réduction. Le plafond légal et la durée minimale sont confirmés; aucune modification de l'algorithme.

### Bonification d'ancienneté : ancienne règle de l'art. 8

L'art. 8 du RGD du 14.08.2017 fourni contient une règle de pondération à 50 % pour certaines périodes privées. Elle est incompatible avec l'art. 5 (1) du RGD traitements dans sa consolidation au 01.08.2026, modifié par le RGD du 06.12.2019. La [circulaire ministérielle n° 3757, section 1.2, p. 4-5](https://maint.gouvernement.lu/dam-assets/circulaires/2020/janvier-juin/3757.pdf) confirme à partir du 01.01.2020 la bonification intégrale des périodes professionnelles (indépendamment du taux de tâche), celle du service provisoire et le départ de computation au troisième échelon dans les carrières ordinaires. L'ancienne pondération n'est donc pas appliquée au moteur actuel. Ce constat ne vaut pas constat d'abrogation formelle de l'article 8. La circulaire apporte un éclairage administratif, non une base réglementaire autonome. Le régime historique reste hors périmètre.

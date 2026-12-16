# Notice de confidentialité — projet pour la bêta publique

**Document de travail, non publié dans l'interface.** Les mentions entre crochets doivent être complétées et validées avant ouverture. Ne pas utiliser ce texte comme attestation de conformité.

## Responsable du traitement

Carrières LU est un projet privé indépendant, sans affiliation à une administration de l'État ou à une commune. Il est exploité par [nom et coordonnées du responsable du traitement, personne physique à confirmer]. Pour les questions relatives aux données personnelles : [adresse de contact dédiée]. [Coordonnées du DPO si applicable.]

## Finalités et données traitées

Le simulateur permet d'établir à titre indicatif une carrière de fonctionnaire ou d'employé communal luxembourgeois et de produire les fichiers PDF et Excel demandés. Il ne rend aucune décision administrative, ne détermine pas de droit individuel et ne se substitue pas à l'autorité compétente.

Les données saisies sont notamment le statut, le groupe, les dates de naissance, de recrutement, d'activité professionnelle, d'examens et de formation, ainsi que les renseignements nécessaires au calcul. Le nom, le prénom et les employeurs sont facultatifs et conservés dans la mémoire de la page du navigateur, sans transmission normale au serveur. Les documents génériques sont personnalisés localement ; les champs PDF restent modifiables après téléchargement. L'application n'utilise pas localStorage ou sessionStorage pour ces données. Privilégiez une simulation sans nom. Les autres renseignements peuvent néanmoins permettre une identification. N'introduisez pas de données sensibles dans les champs libres. Le simulateur est réservé à la simulation, à la formation et au test. Privilégiez les données fictives ou effectivement anonymisées. La saisie de dossiers réels permettant d'identifier un tiers n'est pas autorisée, même si son nom est omis.

Les dates et paramètres nécessaires sont indiqués dans le formulaire ; leur absence peut empêcher le calcul. Le service traite également des métadonnées de connexion pour son fonctionnement, sa sécurité et la prévention des abus.

## Bases juridiques

[Bases proposées, à valider après l'analyse de nécessité et de mise en balance :]

- Simulation et exports demandés : intérêt légitime (article 6, paragraphe 1, point f) du RGPD), consistant à fournir un outil indépendant de compréhension et de projection des carrières.
- Sécurité, disponibilité et journaux techniques nécessaires : intérêt légitime consistant à protéger le service et les données, prévenir les abus et résoudre les incidents.
- Respect des obligations applicables en matière de protection des données : obligation légale (article 6, paragraphe 1, point c), notamment pour le traitement des demandes de droits et les notifications requises.

Le projet ne revendique aucune mission d'autorité publique. Voir l'[analyse préparatoire de l'intérêt légitime](analyse_interet_legitime.md). Le traitement de dossiers identifiables de tiers est exclu des usages autorisés par les conditions d'utilisation ; une éventuelle évolution de ce périmètre nécessiterait une analyse séparée.

## Destinataires et transferts

Seules les données nécessaires au calcul sont transmises par le formulaire au serveur hébergé par Railway. Une requête fabriquée en dehors de l'interface peut toutefois contenir d'autres données ; le serveur refuse les champs nom/employeur non vides sans les réafficher. [Confirmer l'entité contractante, les sous-traitants, les catégories de destinataires et les accès autorisés.] L'application n'utilise pas de service de publicité ou de mesure d'audience. [Confirmer les flux et la configuration définitive.]

[Indiquer les pays de traitement et, le cas échéant, les transferts hors EEE, leur mécanisme de protection et la manière d'obtenir une copie des garanties.] Une région européenne pour le calcul ne garantit pas la localisation de tous les traitements du fournisseur.

## Conservation

Les dossiers ne sont pas enregistrés dans une base de données. Le calcul et les modèles d'export génériques sont produits en mémoire pour répondre à la demande ; la personnalisation est effectuée sur l'appareil. Aucun historique individuel n'est prévu. Ne pas assimiler cette architecture à un effacement garanti de chaque octet à la fin de la requête.

Lorsque la limitation par client est activée, une clé pseudonymisée dérivée de l'IPv4 ou du préfixe IPv6 /64 sert à limiter les demandes. Les entrées inactives depuis cinq minutes sont supprimées lors d'une demande ultérieure ; le redémarrage efface la table. Le fournisseur d'hébergement peut traiter des métadonnées et journaux distincts. [Confirmer leur contenu, les délais de conservation et d'effacement, les accès et les durées applicables aux demandes de droits.]

Les fichiers téléchargés sont conservés sur l'appareil de l'utilisateur sous sa responsabilité. Le navigateur peut conserver temporairement les valeurs saisies ou des informations de navigation. Aucun cookie de suivi n'est utilisé par l'application.

## Droits des personnes

Selon les conditions du RGPD, vous pouvez demander l'accès, la rectification, l'effacement ou la limitation des données. **Vous pouvez vous opposer, pour des raisons tenant à votre situation particulière, aux traitements fondés sur l'intérêt légitime (article 21 du RGPD).** Contact : [adresse dédiée]. La portabilité n'est pas applicable aux traitements reposant uniquement sur l'intérêt légitime ou une obligation légale. L'absence de dossier enregistré peut limiter la possibilité de retrouver une simulation passée ; ne pas demander de données supplémentaires uniquement pour identifier une personne lorsque cela n'est pas nécessaire (art. 11 RGPD).

Vous pouvez introduire une réclamation auprès de la Commission nationale pour la protection des données (CNPD), https://cnpd.public.lu/.

Le service produit une simulation indicative ; il ne prend pas de décision produisant des effets juridiques à votre égard.

## Contrôles à réaliser avant publication (hors notice)

- Déterminer le responsable, le contact, les bases juridiques et, si nécessaire, le DPO. Examiner les articles 13 et 14, notamment si un agent saisit des données relatives à une autre personne.
- Vérifier les contrats, les transferts, les sous-traitants et les durées effectives de conservation de Railway.
- Évaluer les risques, le registre de traitement, la nécessité éventuelle d'une AIPD et les procédures de droits et d'incidents.
- Vérifier la concordance entre la notice et le mode de déploiement effectif. Vérifier la cohérence avec les [conditions d'utilisation](../app/templates/conditions_utilisation.html) et le premier niveau d'information du formulaire. Publier la notice seulement après validation.

Références : [RGPD, chapitre III](https://cnpd.public.lu/fr/legislation/droit-europ/union-europeenne/rgpd/chapitre-3.html), [CNPD — information des personnes](https://cnpd.public.lu/fr/particuliers/vos-droits/droit-a-information.html), [Railway DPA](https://railway.com/legal/dpa).

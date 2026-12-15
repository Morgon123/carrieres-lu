# Notice de confidentialité — projet pour la bêta publique

**Document de travail, non publié dans l'interface.** Les mentions entre crochets doivent être complétées et validées avant ouverture. Ne pas utiliser ce texte comme attestation de conformité.

## Responsable du traitement

Carrières LU est exploité par [identité juridique et coordonnées du responsable]. Pour les questions relatives aux données personnelles : [adresse de contact dédiée]. [Coordonnées du DPO si applicable.]

## Finalités et données traitées

Le simulateur permet d'établir à titre indicatif une carrière de fonctionnaire ou d'employé communal luxembourgeois et de produire les fichiers PDF et Excel demandés. Il ne rend aucune décision administrative, ne détermine pas de droit individuel et ne se substitue pas à l'autorité compétente.

Les données saisies sont notamment le statut, le groupe, les dates de naissance, de recrutement, d'activité professionnelle, d'examens et de formation, ainsi que les renseignements nécessaires au calcul. Le nom, le prénom et les employeurs sont facultatifs. Privilégiez une simulation sans nom, ou utilisez le champ nom modifiable dans le PDF après téléchargement. Les autres renseignements peuvent néanmoins permettre une identification. N'introduisez pas de données de tiers sans être autorisé à le faire ni de données sensibles dans les champs libres.

Les dates et paramètres nécessaires sont indiqués dans le formulaire ; leur absence peut empêcher le calcul. Le service traite également des métadonnées de connexion pour son fonctionnement, sa sécurité et la prévention des abus.

## Bases juridiques

[Identifier et justifier séparément la base de l'article 6 RGPD pour la simulation, les exports, la sécurité, les journaux et la gestion des demandes de droits. Si intérêt légitime : décrire précisément l'intérêt poursuivi et établir la mise en balance. Si consentement : préciser son retrait. Si mission publique : identifier le texte qui fonde la mission.]

Le choix dépend notamment de l'identité de l'exploitant et de son éventuel statut public. Ne pas présumer que l'usage volontaire d'un formulaire constitue un consentement valable ni qu'un simulateur privé exerce une mission publique.

## Destinataires et transferts

Les données nécessaires au calcul sont transmises au serveur hébergé par Railway. [Confirmer l'entité contractante, les sous-traitants, les catégories de destinataires et les accès autorisés.] L'application n'utilise pas de service de publicité ou de mesure d'audience. [Confirmer les flux et la configuration définitive.]

[Indiquer les pays de traitement et, le cas échéant, les transferts hors EEE, leur mécanisme de protection et la manière d'obtenir une copie des garanties.] Une région européenne pour le calcul ne garantit pas la localisation de tous les traitements du fournisseur.

## Conservation

Les dossiers ne sont pas enregistrés dans une base de données. Le calcul et les exports sont produits en mémoire pour répondre à la demande ; aucun historique individuel n'est prévu. Ne pas assimiler cette architecture à un effacement garanti de chaque octet à la fin de la requête.

Lorsque la limitation par client est activée, une clé pseudonymisée dérivée de l'IPv4 ou du préfixe IPv6 /64 sert à limiter les demandes. Les entrées inactives depuis cinq minutes sont supprimées lors d'une demande ultérieure ; le redémarrage efface la table. Le fournisseur d'hébergement peut traiter des métadonnées et journaux distincts. [Confirmer leur contenu, les délais de conservation et d'effacement, les accès et les durées applicables aux demandes de droits.]

Les fichiers téléchargés sont conservés sur l'appareil de l'utilisateur sous sa responsabilité. Le navigateur peut conserver temporairement les valeurs saisies ou des informations de navigation. Aucun cookie de suivi n'est utilisé par l'application.

## Droits des personnes

Selon les conditions du RGPD et la base juridique applicable, vous pouvez demander l'accès, la rectification, l'effacement, la limitation, exercer votre droit d'opposition ou demander la portabilité des données. [Préciser le retrait du consentement si pertinent.] Contact : [adresse dédiée]. L'absence de dossier enregistré peut limiter la possibilité de retrouver une simulation passée ; ne pas demander de données supplémentaires uniquement pour identifier une personne lorsque cela n'est pas nécessaire (art. 11 RGPD).

Vous pouvez introduire une réclamation auprès de la Commission nationale pour la protection des données (CNPD), https://cnpd.public.lu/.

Le service produit une simulation indicative ; il ne prend pas de décision produisant des effets juridiques à votre égard.

## Contrôles à réaliser avant publication (hors notice)

- Déterminer le responsable, le contact, les bases juridiques et, si nécessaire, le DPO. Examiner les articles 13 et 14, notamment si un agent saisit des données relatives à une autre personne.
- Vérifier les contrats, les transferts, les sous-traitants et les durées effectives de conservation de Railway.
- Évaluer les risques, le registre de traitement, la nécessité éventuelle d'une AIPD et les procédures de droits et d'incidents.
- Vérifier la concordance entre la notice et le mode de déploiement effectif. Adapter le premier niveau d'information du formulaire et publier la notice seulement après validation.

Références : [RGPD, chapitre III](https://cnpd.public.lu/fr/legislation/droit-europ/union-europeenne/rgpd/chapitre-3.html), [CNPD — information des personnes](https://cnpd.public.lu/fr/particuliers/vos-droits/droit-a-information.html), [Railway DPA](https://railway.com/legal/dpa).

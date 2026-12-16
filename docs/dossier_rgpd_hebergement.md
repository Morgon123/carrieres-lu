# Dossier RGPD et hébergement — contrôles avant bêta publique

Date : 16.12.2026. Document préparatoire pour l'exploitant privé indépendant de Carrières LU. Ne pas y inscrire de coordonnées personnelles, secrets, journaux bruts ou dossiers individuels. Conserver les preuves contractuelles et le registre effectif dans un espace privé distinct du dépôt GitHub.

## 1. Hébergeur : faits documentés et questions ouvertes

Sources consultées le 16.12.2026 : [DPA Railway](https://railway.com/legal/dpa), [Trust Center et sous-traitants](https://trust.railway.com/item/subprocessors), [journaux](https://docs.railway.com/observability/logs), [observabilité](https://docs.railway.com/observability), [RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj).

| Point | État et action |
|---|---|
| Prestataire | Le DPA public désigne Railway Corporation (États-Unis) et prévoit un rôle de sous-traitant pour les données du client. Vérifier son applicabilité au compte et au service effectivement souscrits ; archiver la version applicable et compléter les informations nécessaires aux annexes. |
| Rôle distinct | Le DPA prévoit également un rôle de responsable indépendant pour certaines données de compte et d'utilisation du fournisseur. Distinguer ces traitements des données des simulations ; demander les précisions nécessaires sur les métadonnées des visiteurs. |
| Transferts | Le DPA prévoit des clauses contractuelles types pour les transferts concernés. Le Trust Center mentionne le Data Privacy Framework ; vérifier la certification actuelle, le périmètre et le mécanisme applicable, les sous-traitants, les pays et les garanties. Une région de calcul européenne ne suffit pas. Documenter l'évaluation de transfert si nécessaire. |
| Journaux | Railway collecte des journaux et métadonnées indépendamment des journaux Uvicorn. Durées annoncées par forfait : Free 3 jours, Trial/Hobby 7 jours, Pro 30 jours, Enterprise jusqu'à 90 jours. Les journaux peuvent redevenir visibles lors d'une montée en gamme. Vérifier la rétention et l'effacement effectifs, y compris copies et sauvegardes. |
| Contrôle réel | Les marqueurs fictifs précédemment recherchés étaient absents des journaux consultés. Répéter sur le build final et vérifier les champs détaillés HTTP, DNS, réseau et éventuelles traces ; pas de corps POST ni d'Authorization dans les journaux accessibles. |
| Configuration | Confirmer forfait, région, isolation, utilisateurs autorisés, absence de collecte additionnelle et export externe de journaux, durée et accès. Les preuves doivent rester privées. |

### Questions à adresser à Railway (projet de message, non envoyé)

Hello,

I operate an independent, non-official career simulation website from Luxembourg. The application processes career dates and parameters in memory; names and employer labels remain in the browser in normal use. There is no application database or stored simulation history. The deployment is intended to run in an EU region.

Before permitting public access, could you confirm for my actual subscription and configuration:

1. Whether the published Data Processing Addendum applies and whether any acceptance or annex completion is necessary.
2. Which infrastructure and subprocessors handle HTTP requests, visitor IP addresses, logs, network metadata, backups and support access; in which countries; and which transfer safeguards apply.
3. Whether HTTP request/response bodies, authorization headers or query parameters are logged or otherwise retained by the platform; the available controls to minimize those data.
4. Actual deletion timelines for HTTP, application, DNS and network logs and associated copies/backups, as distinct from the period visible in the dashboard. The documentation says plan upgrades restore older logs.
5. The process for obtaining assistance with data-subject requests, deletion and personal-data breaches.

No real visitor or personnel data are included in this inquiry. Thank you.

## 2. Registre préparatoire (article 30)

Même en l'absence de base de données, un service récurrent peut traiter des données personnelles ; ne pas supposer que l'exception pour une petite organisation est applicable. Compléter et conserver le registre en privé.

| Traitement | Données et personnes | Finalité / base envisagée | Conservation / destinataires |
|---|---|---|---|
| Simulation et exports | Dates, statut, groupe, conditions statutaires des personnes simulant leur carrière ; données fictives ou anonymes recommandées ; dossiers réels de tiers interdits | Simulation demandée, intérêt légitime sous réserve de validation de la mise en balance | Mémoire pendant la demande ; hébergeur et sous-traitants à préciser. Aucun historique applicatif. |
| Sécurité et disponibilité | Métadonnées de connexion ; clé HMAC de quota lorsque activée | Intérêt légitime, prévention des abus et sécurité | Table volatile ; suppression des entrées inactives lors d'une demande ultérieure après 5 minutes, redémarrage ; journaux fournisseur à confirmer. |
| Gestion des droits et incidents | Coordonnées de contact, échanges strictement nécessaires, éléments de preuve | Obligation légale lorsqu'applicable | Durée proportionnée à définir et justifier ; hébergeur et autorités selon le cas. |

Responsable et coordonnées : à renseigner dans le registre privé. Références : analyse_interet_legitime.md, notice_confidentialite_publique_projet.md, revue_securite_applicative.md. Évaluer et consigner les obligations relatives à l'AIPD et au DPO ; ne pas déduire leur absence du seul statut de projet privé.

## 3. Procédure de droits

- Prévoir une adresse électronique dédiée, contrôlée régulièrement, protégée par authentification forte. Publier l'identité réelle et les coordonnées appropriées dans la notice ; aucune publication de l'adresse privée dans GitHub.
- Accuser réception, noter la date et instruire la demande. Vérifier l'identité proportionnellement au doute réel ; ne jamais demander systématiquement une copie de pièce d'identité ni un dossier complet.
- Répondre sans retard indu et dans le délai d'un mois prévu par l'article 12 ; une prolongation de deux mois peut être justifiée par la complexité ou le nombre de demandes, avec information motivée dans le premier mois.
- Rechercher uniquement les informations effectivement détenues, y compris l'assistance du fournisseur si nécessaire. L'article 11 ne justifie pas un refus automatique ; ne pas créer un historique pour pouvoir identifier les personnes. Expliquer les limites de recherche et les droits de réclamation.
- Répondre aux demandes d'opposition selon l'article 21 ; traiter les demandes de limitation/effacement/accès/rectification selon leur applicabilité. Conserver la preuve minimale de la réponse selon une durée documentée.

## 4. Procédure d'incident

- Contenir immédiatement : fermer l'accès public ou retirer le domaine du service concerné, conserver les éléments de preuve nécessaires en privé, révoquer les secrets affectés. Ne pas modifier le service historique sans nécessité.
- Identifier la nature de la violation, données et personnes concernées, conséquences et mesures. Contacter Railway par son canal approprié ; ne pas transmettre de données supplémentaires non nécessaires.
- Documenter toute violation. Si la violation présente un risque pour les droits et libertés, notifier la CNPD sans retard indu et si possible sous 72 heures après en avoir pris connaissance ; expliquer tout retard. Si risque élevé, informer les personnes concernées conformément à l'article 34, sous réserve de ses exceptions.
- Réexaminer la configuration, les mesures techniques et le risque avant réouverture ; décision explicite de l'exploitant.

## 5. Blocage avant publication

Confirmer l'identité et le canal de contact public, le forfait et la région Railway, le DPA et les transferts, les délais de conservation, la mise en balance, les modalités des droits et le contrôle de l'hébergeur. La notice provisoire n'est pas remplacée à ce stade. Les contrôles de charge et du proxy restent à réaliser dans l'environnement privé. Le verrou de publication dans le code reste fermé. Les documents ne constituent pas une certification juridique ni une validation des dispositions contractuelles propres au compte.

## 6. Choix de l'exploitant et préparation de la notice

Le 16.12.2026, l'exploitant a confirmé le forfait Hobby, son intention de créer une adresse électronique dédiée et l'absence de choix définitif du domaine. Selon la documentation Railway déjà recensée, le forfait Hobby offre sept jours de visibilité des journaux ; le délai réel d'effacement demeure à confirmer auprès du fournisseur. Le domaine Railway ou un domaine personnalisé restent possibles ; le futur hôte exact sera défini lors de la configuration de la bêta.

La notice préparée dans `app/templates/notice_publique.html` est configurable à l'exécution, sans inscrire les coordonnées dans le dépôt. Renseigner les variables **uniquement dans le service concerné**, pas dans les variables partagées héritées par la production. Les valeurs sont du texte brut, sur une ligne, destinées à être affichées publiquement après autorisation ; elles ne sont pas des secrets à insérer dans la notice. Ne jamais y mettre un mot de passe, un jeton, une adresse privée non destinée à publication ou des données de tiers.

| Variable | Contenu à fournir après vérification |
|---|---|
| CARRIERES_PRIVACY_CONTROLLER | Identité réelle et coordonnées appropriées du responsable |
| CARRIERES_PRIVACY_EMAIL | Adresse de contact dédiée, fonctionnelle |
| CARRIERES_PRIVACY_RECIPIENTS | Prestataires, catégories de destinataires et accès autorisés |
| CARRIERES_PRIVACY_TRANSFERS | Pays, transferts, mécanismes et garanties vérifiés |
| CARRIERES_PRIVACY_RETENTION | Métadonnées et durées effectives ou critères de conservation confirmés par Railway |
| CARRIERES_PRIVACY_RIGHTS_RETENTION | Durée ou critères de conservation proportionnés des demandes de droits et incidents |
| CARRIERES_PRIVACY_DATE | Date de version validée, AAAA-MM-JJ |
| CARRIERES_PRIVACY_DPO | Facultatif, coordonnées du DPO si désigné |
| CARRIERES_PRIVACY_PREVIEW | yes pour un aperçu de la future notice uniquement en mode privé protégé par mot de passe |
| CARRIERES_PRIVACY_APPROVED | Ne pas définir à yes avant validation réelle du contenu, de la licéité et des garanties |

Le contrôle de configuration vérifie présence, longueur, date et syntaxe simple du courriel ; il ne valide pas les faits, le contrat ni la licéité. L'aperçu décrit le futur quota public même si le quota reste désactivé sur le service de test ; il est marqué comme aperçu. En cas de valeurs manquantes/invalides, la version privée conserve l'information provisoire. Le mode public exige la configuration complète, une approbation explicite et toutes les conditions de publication antérieures, notamment le verrou source fermé par défaut. Ne pas modifier ce verrou à cette étape. La base juridique inscrite dans le modèle correspond à la mise en balance préparatoire (art. 6(1)(f) et 6(1)(c) selon finalité), à confirmer avant approbation.

Prochaines actions de l'exploitant : créer le courriel dédié ; envoyer la demande préparée à Railway et conserver les réponses en privé ; terminer la mise en balance et les contrôles de configuration. Les tests de performance et proxy restent à effectuer depuis le poste privé autorisé.

## 7. Décision du 16.12.2026 : bêta fermée en premier

L'exploitant dispose désormais d'une adresse dédiée (à renseigner dans Railway, sans inscription dans Git). Il retient Railway Hobby comme hébergeur provisoire de la bêta fermée, sans décision sur l'hébergeur définitif. Les confirmations contractuelles détaillées demeurent ouvertes : cette décision n'est ni une validation des transferts ni une conclusion de conformité au RGPD. Les coordonnées du responsable et l'information adaptée aux testeurs restent à confirmer.

Le périmètre de la bêta est celui d'un essai par des personnes invitées, authentifiées, utilisant exclusivement des dossiers fictifs ou effectivement anonymisés. Même en bêta fermée, les métadonnées de connexion et les éventuels échanges avec les testeurs peuvent être des données personnelles. Le verrou de publication publique demeure fermé ; aucune approbation de la notice publique ni activation du proxy n'est déduite du choix de l'hébergeur. Voir [plan de bêta fermée](beta_fermee.md).

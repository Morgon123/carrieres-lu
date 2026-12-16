# Analyse de l'intérêt légitime — projet (16.12.2026)

## Contexte et périmètre

Le propriétaire a confirmé que Carrières LU sera exploité à titre privé, indépendant et non officiel. Hypothèse de travail : exploitant personne physique, simulateur gratuit. L'identité et les coordonnées publiques du responsable restent à confirmer. Ce document est une analyse préparatoire, non une validation juridique finale.

Le RGPD s'applique au service mis à disposition du public dès lors que des données personnelles sont traitées, même sans conservation permanente. L'exception domestique ne saurait être invoquée pour le seul motif que l'exploitant agit à titre privé.

Références : art. 2, 4, 5, 6, 11, 12 à 14, 21, 25, 28, 30, 32 à 35 et 44 et suivants du RGPD ; considérants 47 et 49 ; [lignes directrices 1/2024 du CEPD, version 2](https://www.edpb.europa.eu/documents/guideline/guidelines-12024-on-processing-of-personal-data-based-on-article-61f-gdpr_en) ; [CNPD, licéité](https://cnpd.public.lu/fr/professionnels/obligations/obligations-rgpd/liceite.html).

## 1. Intérêts poursuivis

| Finalité | Intérêt précis | Base envisagée |
|---|---|---|
| Simulation demandée | Permettre à l'utilisateur de comprendre et vérifier une projection statutaire indicative, sans décision administrative. | Art. 6(1)(f), sous réserve de mise en balance |
| Export demandé | Remettre à l'utilisateur une fiche exploitable et imprimable correspondant au calcul. | Art. 6(1)(f), même réserve |
| Sécurité et disponibilité | Empêcher les abus, préserver le service et limiter les risques pour les données. | Art. 6(1)(f) |
| Journaux techniques | Détecter les erreurs et incidents et maintenir le service ; limiter les métadonnées au strict nécessaire. | Art. 6(1)(f), à confirmer selon les traitements effectifs du fournisseur |
| Obligations RGPD | Répondre aux demandes de droits, notifier les violations lorsque requis et démontrer la conformité. | Art. 6(1)(c), dans la mesure des obligations applicables |

Aucun intérêt public au sens de l'art. 6(1)(e) n'est revendiqué. Aucun consentement n'est déduit du simple usage du formulaire. Examiner séparément toute nouvelle finalité (p. ex. comptes, historique, statistiques, publicité).

## 2. Nécessité

- Les dates de naissance, de recrutement, de périodes antérieures et les conditions statutaires déterminent les résultats ; une donnée nécessaire à une règle doit être distinguée d'une donnée seulement utile à la présentation.
- Les noms et les employeurs ne sont pas nécessaires au calcul. Le champ PDF modifiable permet de compléter le nom localement. Décision du propriétaire du 16.12.2026 : conserver les champs facultatifs côté navigateur uniquement. Le formulaire ne transmet ni nom ni employeur ; le serveur produit des libellés génériques et refuse les champs identifiants non vides. Les exports sont personnalisés sur l'appareil. Cette architecture réduit la nécessité de traiter des identifiants directs sans rendre les dates anonymes. Les tests automatisés et les vérifications fonctionnelles sur Railway ont validé le parcours normal ; ils ne prouvent pas l'impossibilité de transmettre volontairement des identifiants dans une requête forgée.
- La génération côté serveur correspond à l'architecture actuelle ; examiner à terme l'alternative du calcul entièrement local dans le navigateur, qui réduirait les données transmises.
- La clé HMAC de quota est bornée, pseudonymisée et volatile. L'IP brute est néanmoins traitée par l'infrastructure ; confirmer les délais, accès, nécessité et alternatives aux journaux.
- Aucun historique, compte utilisateur, suivi d'audience ou publicité n'est nécessaire aux finalités retenues.

## 3. Mise en balance

### Cas A : l'utilisateur simule sa propre carrière

Les adultes utilisant volontairement un simulateur peuvent raisonnablement s'attendre au traitement des paramètres nécessaires à leur demande. Les bénéfices sont l'accessibilité et la compréhension des règles de rémunération. Les risques incluent la réidentification à partir des dates, la divulgation d'informations professionnelles, les erreurs de projection, la fuite de fichiers téléchargés et l'accès par des prestataires.

Garanties : traitement limité à la demande, absence de dossier permanent, données fictives ou noms omis recommandés, export nominatif possible localement, HTTPS, no-store, limites de ressources, séparation des services, notice claire et exercice des droits. Conclusion provisoire : intérêt légitime plausible pour les données nécessaires, sous réserve de confirmation des garanties et de la configuration réelle.

### Cas B : simulation fictive ou effectivement anonyme

Les données qui ne permettent pas raisonnablement d'identifier une personne ne sont pas des données personnelles. Les métadonnées de connexion restent à examiner séparément. Un pseudonyme ou l'absence de nom n'est pas en soi une anonymisation.

### Cas C : dossier d'un agent saisi par un tiers, notamment un service RH

Risque et attentes différents : l'agent peut ignorer la transmission de ses informations à un service indépendant. L'autorisation professionnelle, la confidentialité, l'information art. 14, la qualification des rôles et les éventuelles obligations contractuelles ne se déduisent pas du fait que le formulaire est accessible. Une administration qui décide d'utiliser le service doit examiner sa propre base juridique et ses obligations ; la qualification de Carrières LU comme responsable, sous-traitant ou autre rôle dépend de la situation effective.

**Conclusion provisoire : ce cas est exclu des usages autorisés.** Les conditions d'utilisation préparées le 16.12.2026 interdisent les dossiers réels identifiables de tiers et recommandent les données fictives ou effectivement anonymisées. Cette restriction d'usage ne garantit pas qu'un utilisateur ne transmettra jamais de données personnelles ; la licéité et les garanties doivent être validées avant ouverture.

## 4. Conditions de validation

- Confirmer le public visé et le périmètre des données réellement autorisées.
- Confirmer l'identité et les coordonnées du responsable ; ne pas publier de coordonnées privées dans le dépôt sans décision explicite.
- Examiner les contrats, le DPA et les transferts Railway ; établir le contenu et la durée des journaux, les accès et les garanties.
- Terminer les essais Railway de ressources et de proxy, traiter les risques de sécurité résiduels et documenter les mesures.
- Prévoir le droit d'opposition (art. 21) et une procédure de droits/violations ; ne pas collecter des données supplémentaires uniquement pour identifier un ancien dossier (art. 11).
- Évaluer les obligations de registre, d'AIPD et de désignation d'un DPO selon les traitements effectifs.
- Date, version et approbation du responsable à consigner. Réexaminer si le public, l'hébergeur, les données ou les fonctionnalités changent.

Le verrou public reste fermé tant que ces points ne sont pas validés.

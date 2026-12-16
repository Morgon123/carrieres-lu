# Plan de bêta fermée — Carrières LU

Décision du 16.12.2026 : Railway Hobby provisoire, domaine définitif non choisi, adresse de contact dédiée disponible (hors dépôt). La bêta fermée n'est pas le mode `public-beta`.

## Version de référence

Préparer une branche stable `release/0.2` après validation fonctionnelle finale du propriétaire. Ne pas modifier main ou release/0.1. Créer un service/environnement Railway distinct de development et production, associé à cette branche stable ; aucune synchronisation automatique des changements de développement. Un déploiement séparé consomme des ressources supplémentaires. Vérifier le budget avant création ; ne pas créer un autre service sans décision de l'exploitant.

## Contrôles avant invitations

- Conserver `CARRIERES_MODE=private`, `CARRIERES_PROXY=off` jusqu'aux tests du proxy. Le verrou source PUBLICATION_AUTORISEE reste False.
- Identifiants Basic uniques, mot de passe aléatoire robuste, différents des services existants. Partager uniquement avec les testeurs désignés par un canal privé. Une paire d'identifiants commune ne fournit ni comptes individuels ni révocation par personne ; changer le mot de passe si un accès doit être retiré ou si un secret est divulgué. Ne pas partager les identifiants Railway ou GitHub.
- Une réplique, région européenne confirmée, HTTPS, healthcheck /health, aucun proxy TCP ni accès réseau non maîtrisé, aucune base ni volume. Vérifier les réponses 401 sans identifiants sur les routes applicatives et les documents d'information. Ne pas confondre noindex avec une protection d'accès.
- Vérifier les ressources, limites, budget, charge et refus contrôlés avec [la procédure Railway](verification_railway.md). Revoir les avis résiduels et les risques des dépendances avant invitations. Si le proxy par client n'est pas validé, ne pas l'activer ; garder les quotas globaux existants et un petit groupe d'essai.
- Vérifier les journaux de la version finale. Confirmer l'application du DPA et les garanties nécessaires aux traitements effectifs, notamment métadonnées de connexion ; l'accès fermé n'exonère pas des obligations RGPD. Informer les testeurs de l'identité du responsable, du contact dédié, des finalités, destinataires, transferts, conservation et droits selon les traitements effectifs avant leur participation. Ne pas utiliser de notice publique incomplète comme notice définitive.
- Limiter les essais aux dossiers fictifs ou effectivement anonymisés, y compris les noms locaux ; aucun dossier réel identifiable, aucun fichier réel transmis par courriel. Recueillir des retours sans données de personnel. Indiquer clairement les règles au 01.08.2026 et l'absence de valeur administrative.
- Convenir d'une durée et d'un groupe de testeurs limités ; tenir la liste d'accès en privé. Révoquer les accès et fermer le service si nécessaire. Examiner les retours, corriger sur development puis promouvoir une version testée distincte.

## Contact et publication

L'adresse dédiée est fournie via CARRIERES_PRIVACY_EMAIL, pas dans Git. Le modèle public configurable reste préparatoire jusqu'à validation réelle. L'approbation de la notice publique et le choix d'un hébergeur définitif sont des étapes distinctes. La bêta fermée ne permet pas de déduire une autorisation de publication publique.

## Critères de sortie

Validation métier, fonctionnement des exports, absence de fuite observée, stabilité et coûts mesurés, revue des risques résiduels, conformité adaptée aux traitements réels et décision explicite de l'exploitant avant tout élargissement. Revoir l'hébergement à l'issue de la bêta.

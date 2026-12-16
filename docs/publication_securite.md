# Version 0.1 et préparation de la publication

## Référence stable

- Version de référence : 0.1 (15.12.2026).
- Commit exact : `89f06dca43a4e3e4d3474f08d4f46a64074236d3`.
- Branche de référence : `release/0.1` (ne pas y apporter de modifications).
- [CI de référence](https://github.com/Morgon123/carrieres-lu/actions/runs/49491208149) : tests Python, Chromium et conteneur réussis.
- Périmètre : 34 sous-groupes, 115 références légales, calculs, exports PDF/Excel, supplément personnel à 55 ans.
- `main` reste la source du déploiement privé existant.
- Le développement de la phase 1 se fait dans `phase-1-public-security`, sans fusion automatique dans main.

Il s'agit d'un gel du code source et des données statutaires. Les dépendances Python et l'image Docker de base n'étaient pas verrouillées par empreinte dans la version 0.1 : reconstruire ce commit ultérieurement ne garantit donc pas un conteneur identique bit pour bit. Pour conserver le binaire actuellement déployé, garder également le déploiement Railway réussi (si encore disponible). La création d'un tag Git et d'une release GitHub est à finaliser avec les droits correspondants ; ne jamais déplacer un tag de version publié.

Pour créer le tag Git, depuis un clone à jour du dépôt :

```bash
git fetch origin
git tag -a v0.1.0 89f06dca43a4e3e4d3474f08d4f46a64074236d3 -m "Carrières LU 0.1"
git push origin v0.1.0
```

## Retour à 0.1

Si le déploiement actuel fonctionne, aucune opération n'est requise. En cas de problème ultérieur, utiliser le rollback Railway vers le déploiement réussi correspondant à ce SHA, s'il est encore disponible, ou sélectionner `release/0.1` comme branche source du service et déployer. Conserver les identifiants privés et la configuration HTTPS. Ne pas supprimer la branche de développement, ni réécrire l'historique de main par force-push. Le retour au code 0.1 ne restaure pas automatiquement les variables d'environnement, les dépendances ou les paramètres d'hébergement.

## Phase 1 — préparation uniquement, pas de publication

### Étape 1 : socle de sécurité

- Modes explicites `CARRIERES_MODE=private` ou `local`. Les déploiements Railway avec les identifiants existants restent privés même sans variable de mode. Un mode inconnu, public à ce stade, ou local sur Railway renvoie HTTP 503. Le mode local est réservé à une machine de développement, écoutant sur 127.0.0.1 ; sur tout autre hébergeur configurer explicitement private et les identifiants.
- Politique CSP sans scripts ou styles inline, protection contre l'intégration dans des frames, permissions du navigateur restreintes, absence de mise en cache et de référent, directive noindex pour la version privée.
- Formulaires URL-encodés uniquement (pas de téléversement), limite du corps 64 Kio contrôlée pendant la lecture même sans Content-Length, 600 champs au plus, 200 caractères par valeur, 100 périodes au plus. Contrôles sur calcul et exports. Aucun changement de règles statutaires.
- Tests des modes et des limites, y compris les réponses de rejet.

Ces limites initiales sont volontairement conservatrices et pourront être ajustées après essais. Elles ne suffisent pas à protéger le service contre tous les abus.

### Étape 2 : limites de débit et de concurrence

| Protection | Limite initiale |
|---|---|
| Calculs et exports cumulés | Budget global de 60 requêtes/minute, rafale de 12 |
| Échecs d'authentification privée | 20/minute, rafale de 10, suspension temporaire de la vérification si épuisé |
| Lectures de formulaires simultanées | 4 |
| Délai total de réception d'un formulaire | 5 secondes |
| Calcul/export simultané | 1, sans file d'attente |
| Concurrence Uvicorn | 32 |
| Inactivité HTTP keep-alive | 5 secondes |

Les POST invalides consomment également le budget de débit. Les réponses de saturation utilisent HTTP 429 ou 503 avec Retry-After ; les réceptions trop lentes sont rejetées avec HTTP 408. Le traitement synchrone est déplacé vers un thread dédié afin de laisser la boucle ASGI disponible. Le créneau de travail est libéré à la fin effective du futur, même si le client se déconnecte. Aucune adresse IP ni donnée de dossier n'est stockée par les compteurs.

Limites et hypothèses : un seul processus Uvicorn et une seule réplique, compteurs globaux volatils réinitialisés au redémarrage. Le débit global des POST est désactivé en mode local pour les tests ; les limites de lecture et de concurrence restent actives. Les en-têtes proxy ne sont pas interprétés par Uvicorn. Aucun quota par adresse IP n'est revendiqué : le filtrage par client au proxy de confiance reste à configurer avant publication. Le refroidissement des tentatives Basic peut affecter tous les utilisateurs privés en cas d'abus. Le délai de 5 secondes porte sur la réception, pas sur l'exécution Python ; un délai d'exécution réellement interruptible nécessiterait un processus isolé et une supervision. La limite Uvicorn peut rejeter les connexions avant que l'application ajoute ses en-têtes. Les limites doivent être confirmées par un essai de charge et la configuration du proxy de production.

### Étape 3 : minimisation des données et confidentialité

Les noms et employeurs sont facultatifs dans le formulaire et les exports. L'interface fournit les libellés « Simulation sans nom » et « Période n » en l'absence de valeur, sans modifier les règles du moteur. Le PDF contient un champ AcroForm nom/prénom, vide si aucun nom n’a été saisi ; il peut être complété et enregistré localement dans un lecteur PDF compatible. Le nom n’est pas répété en texte fixe dans les conditions. La police standard du formulaire PDF peut limiter certains caractères et la longueur visible à l’impression. Les dates restent obligatoires selon les règles de saisie. Les informations sont traitées par le serveur ; l'absence de nom ne garantit pas l'anonymat.

Pas de base de dossiers, de suivi d'audience ni de cookies de suivi dans l'application. Les PDF et XLSX sont produits en mémoire, y compris les feuilles XML intermédiaires d'Excel (adaptation des API internes d'openpyxl 3.1.5, version fixée et tests de non-régression à refaire lors des mises à jour). Les exceptions imprévues du traitement des dossiers donnent lieu à un code d'incident aléatoire et un message générique, sans journalisation des valeurs ou trace d'exception. Les journaux d'accès Uvicorn sont désactivés dans Docker et les commandes locales documentées.

La page /confidentialite et l'information dans le formulaire sont provisoires, réservées à la version privée de test. Vérifier encore les journaux de l'hébergeur et de ses infrastructures, les métadonnées et durées de conservation, la notice RGPD complète et les conditions du fournisseur. Aucune affirmation de conformité définitive.

### Étape 4 : verrouillage et audit des dépendances

Les fichiers requirements.txt et requirements-dev.txt fixent les versions directes et transitives observées lors du CI réussi 49554574029 (Python 3.12 sous Linux). Le Dockerfile fixe également l'image Python par son empreinte SHA-256. Le CI et la construction du conteneur installent sans résolution de dépendances supplémentaire et exécutent pip check. Les fichiers de verrouillage ne contiennent pas encore les empreintes des archives Python ; ils ne constituent pas une garantie de reconstruction bit pour bit. Les correctifs Debian disponibles sont appliqués par apt-get upgrade lors de la construction, de sorte que les versions des paquets système peuvent évoluer malgré l'empreinte fixe de l'image de base. Les autres systèmes d'exploitation peuvent nécessiter des dépendances conditionnelles supplémentaires.

Le workflow Audit de sécurité exécute pip-audit 2.10.1 sur les versions verrouillées (production et tests) et Trivy 0.77.0 sur l'image Docker construite, avec échec du job en présence de vulnérabilités HIGH ou CRITICAL pour Trivy. Le scanner d'image est lui-même fixé par empreinte, reçoit uniquement une archive de l'image en lecture seule et n'a pas accès au socket Docker ni à des identifiants Railway. Les résultats d'audit ne sont pas assimilables à un audit complet du code ni à une garantie d'absence de vulnérabilités. Examiner tout échec, y compris les erreurs réseau ou de base de vulnérabilités, avant une promotion de version.

Premier audit du 15.12.2026 ([CI 49555894232](https://github.com/Morgon123/carrieres-lu/actions/runs/49555894232)) : pip-audit ne trouve aucune vulnérabilité connue ; Trivy relève 56 occurrences HIGH, aucune CRITICAL, dans les paquets système Debian, dont plusieurs occurrences du même CVE pour des paquets différents. Des correctifs sont disponibles notamment pour glibc, OpenSSL et zstd. Le Dockerfile applique désormais les mises à jour disponibles. Le [second audit 49556361092](https://github.com/Morgon123/carrieres-lu/actions/runs/49556361092) après mise à jour rapporte 47 occurrences HIGH, zéro CRITICAL, sans version corrigée indiquée pour les occurrences restantes. Les 47 occurrences correspondent à 11 CVE distinctes. La décision de publication reste suspendue à la revue de leur exploitabilité et des alternatives de conteneur. Aucune exclusion de scanner. Les audits se déclenchent sur les commits et les pull requests. Une exécution périodique et la configuration Dependabot devront être établies sur la branche par défaut après validation de la nouvelle version, sans modifier la référence 0.1. Pas de mise à jour automatique des dépendances en production. Réexaminer régulièrement l'image de base, les versions Python et les dépendances ; tester les mises à jour sur la branche de développement. Les API internes openpyxl imposent en particulier des tests des exports Excel en mémoire.

### Étape 5 : premier essai HTTP et préparation du proxy

L'essai `tests/charge_http.py` est exécuté dans le CI contre le conteneur réellement lancé : deux demandes séquentielles par route, quatre exports PDF simultanés avec 84 périodes fictives, contrôle du healthcheck pendant la rafale, puis vérification de reprise. Les réponses 429/503 lors de la rafale doivent comporter Retry-After ; les exports réussis doivent avoir la signature attendue et Cache-Control: no-store. Les fichiers restent en mémoire. Le script affiche les durées, tailles et codes HTTP ; docker stats fournit un instantané de consommation, pas un maximum de mémoire. Ce test court n'est pas un benchmark de capacité ni une simulation d'attaque.

Pour tester votre propre environnement Railway development (jamais main ni un service tiers), avec Python 3.12 et les dépendances de développement installées :

```bash
python tests/charge_http.py --url https://VOTRE-DOMAINE-DE-DEVELOPPEMENT --preproduction
```

Saisir les identifiants de test au terminal ; le mot de passe n'est pas affiché. Ne pas les mettre dans l'URL. Ne pas lancer plusieurs exemplaires simultanément. Regarder la consommation CPU et mémoire dans Railway Metrics pendant l'essai. Aucune mesure du service Railway réel n'est réalisée par le CI.

La [documentation Railway Specs & Limits](https://docs.railway.com/networking/public-networking/specs-and-limits) indique que X-Real-IP identifie le client et que le trafic public est chiffré, mais ne suffit pas à démontrer que l'en-tête fourni par un client est systématiquement écrasé dans notre configuration. Ne pas activer la confiance proxy ou les quotas par IP à ce stade. Vérifier la chaîne proxy, les chemins d'accès directs et les en-têtes falsifiés en préproduction. Les [Edge rules](https://docs.railway.com/networking/edge-rules) permettent notamment le blocage, le challenge et le contournement du cache selon le forfait ; elles ne documentent pas de quota par client. Ne pas assimiler un challenge à un limiteur de débit. Choisir ensuite une protection par client au proxy de confiance (Railway ou fournisseur externe), vérifier que le chemin direct ne permet pas de la contourner, et désactiver la mise en cache des résultats et exports. Aucun changement de configuration Railway ni ouverture publique à cette étape.

### Étape 6 : comparaison de l'image de base et revue préliminaire des CVE

Le [CI 49557868602](https://github.com/Morgon123/carrieres-lu/actions/runs/49557868602) confirme 89 tests réussis, Chromium et le test HTTP du conteneur. Sur quatre demandes PDF concurrentes, une aboutit (0,204 s), trois sont rejetées avec HTTP 503 ; les calculs et exports suivants réussissent. Instantané de mémoire après l'essai : 55,31 Mio (ni pic ni mesure Railway). Le budget de ressources et les limites au proxy restent à valider en préproduction.

Les onze CVE restantes relevées par Trivy dans le second audit se répartissent par paquet source. Revue préliminaire de l'exposition, fondée sur les intitulés du scanner et l'architecture applicative (pas une conclusion de non-exploitabilité) :

| Composant | CVE | Exposition à vérifier |
|---|---|---|
| util-linux | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 | Opérations de montage, namespaces et cgroups : aucune utilisation prévue par le service ; vérifier les capacités et privilèges du conteneur réellement hébergé. |
| acl | CVE-2026-54369 | Traversée de liens et élévation locale de privilèges : vérifier les chemins accessibles en écriture et les permissions effectives. |
| ncurses | CVE-2025-69720 | Bibliothèque de terminal : aucune interface terminal exposée ; vérifier les appels indirects. |
| sqlite | CVE-2026-119373, CVE-2026-119374, CVE-2026-119379 | Pas de stockage SQLite des dossiers ni de téléversement de base ; vérifier les usages indirects des bibliothèques. |
| systemd | CVE-2026-16742 | systemd-homed : pas de service de gestion des comptes prévu dans l'image ; vérifier le processus et les dépendances réelles. |
| perl | CVE-2026-9538 | Archive-Tar : pas de traitement d'archives téléversées ; vérifier les composants installés et leurs appels. |

Les identifiants ci-dessus sont ceux du journal Trivy ; une revue des avis éditeur et des préconditions d'exploitation reste nécessaire. Le service utilise un utilisateur non-root, mais cela ne démontre ni l'absence de privilèges supplémentaires ni l'impossibilité d'une exploitation en chaîne. Aucune exclusion du scanner et aucune acceptation de risque à ce stade.

Le workflow expérimental `.github/workflows/image-experimentale.yml` compare une base Python 3.12 slim Debian Bookworm. Il résout l'empreinte de l'image candidate lors de l'essai, construit à partir d'une copie temporaire du Dockerfile, vérifie les calculs et les exports HTTP puis exécute le même scanner avec le même seuil. Il ne modifie pas le Dockerfile, ne publie aucune image et ne déploie rien. Bookworm n'est qu'une candidate : même un meilleur résultat ne suffit pas à justifier un retour vers une distribution plus ancienne ; vérifier sa durée de support, l'ensemble des dépendances, les tests de régression et la sécurité réelle. Le choix de l'image reste ouvert.

### Étape 7 : résultats Bookworm et quota client expérimental

Le [CI 49559689059](https://github.com/Morgon123/carrieres-lu/actions/runs/49559689059) confirme le fonctionnement de la candidate Bookworm (empreinte `sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64`), mais Trivy relève 69 occurrences HIGH et 2 CRITICAL, contre 47 HIGH et 0 CRITICAL pour Trixie. La mémoire instantanée après essai est comparable (55,47 Mio contre 55,31 Mio). La candidate Bookworm est écartée. Le Dockerfile reste inchangé et les CVE Trixie restent à examiner.

Les [spécifications Railway](https://docs.railway.com/networking/public-networking/specs-and-limits) identifient X-Real-IP comme l'adresse distante. Les réponses du [bot d'assistance Railway](https://station.railway.com/questions/railway-http-ingress-and-trusted-client-a25955eb) indiquent que les en-têtes sont remplacés à l'edge HTTP public, mais pas sur le réseau privé ou un proxy TCP. Ce n'est pas une garantie contractuelle ni une confirmation humaine. Pas de plage IP stable de proxy ni d'attestation d'origine. Le modèle envisagé est donc un service unique, dans un environnement isolé, sans proxy TCP, sans autre service ni intermédiaire non maîtrisé, avec un accès HTTPS public protégé par Basic en préproduction. Aucun recours à X-Forwarded-For, aucune confiance générique dans les en-têtes Uvicorn.

Le quota client est désactivé par défaut. Pour tester uniquement dans l'environnement Railway privé séparé, vérifier cette architecture et définir `CARRIERES_PROXY=railway-edge` avec `CARRIERES_MODE=private` et les identifiants de test. L'activation exige également les variables Railway de projet et d'environnement. Une configuration inconnue est fermée (503). Ne jamais activer sur le service existant sans vérifier la topologie. Les requêtes GET et le healthcheck ne consomment pas le quota ; seuls les POST de calcul/export après authentification sont concernés. Les échecs d'authentification restent soumis au budget global existant.

| Protection supplémentaire | Valeur initiale |
|---|---|
| POST par client (calculs et exports cumulés) | 12/minute, rafale de 6 |
| Clé | IPv4 ou préfixe IPv6 /64, HMAC avec secret aléatoire du processus |
| Table | 2 048 clés maximum, sans éviction d'un quota actif |
| Expiration | Après 5 minutes sans demande, suppression paresseuse à la demande suivante ; effacement au redémarrage |
| En-tête absent, dupliqué ou invalide | HTTP 400, sans repli sur un autre en-tête |
| Quota épuisé / table pleine | HTTP 429 avec Retry-After |

Le quota par client précède le quota global de 60/minute ; les demandes déjà refusées par le quota client ne l'épuisent pas. Les adresses brutes ne sont pas conservées par le compteur. Les clés pseudonymisées constituent néanmoins des données à prendre en compte dans la notice RGPD. Les adresses partagées (NAT, réseau communal) et les préfixes IPv6 communs partagent un quota. Un attaquant distribué peut toujours saturer la table ou le budget global. Cette protection applicative ne remplace pas un filtrage en amont ni des limites de connexion. Les seuils restent provisoires ; un seul processus et une seule réplique.

Après déploiement privé de cette branche, en période calme et après recharge du quota, exécuter depuis son poste avec les dépendances de développement :

```bash
python tests/verification_proxy.py --url https://VOTRE-DOMAINE-DE-DEVELOPPEMENT --preproduction
```

Le script envoie sept petits POST volontairement invalides avec des IP fictives différentes dans les en-têtes et un doublon sur le dernier POST. Le résultat attendu, en moins de cinq secondes, est six HTTP 415 puis un HTTP 429. Ce test n'enregistre pas l'IP réelle et ne prouve pas à lui seul l'isolation ni tous les comportements de l'edge. Répéter après recharge depuis deux accès internet indépendants et, si disponibles, IPv4 et IPv6 ; vérifier également que la configuration Railway ne comporte aucun chemin de contournement. L'essai de charge standard à dix POST est à réaliser avec le quota expérimental désactivé, ou à adapter pour respecter le quota. Une fois les tests terminés, supprimer la variable CARRIERES_PROXY ou la remettre à off si les résultats sont incertains. Ne pas utiliser de données réelles.

Aucune modification de Railway, activation publique ni acceptation définitive du modèle de confiance n'a été effectuée. Le passage au mode public reste bloqué.

### Étape 8 : restrictions du conteneur et contrôle de préproduction

Le [CI 49560992520](https://github.com/Morgon123/carrieres-lu/actions/runs/49560992520) valide 94 tests, Chromium et le conteneur avec le quota client désactivé par défaut. L'audit 49560992411 rapporte toujours 47 HIGH et 0 CRITICAL ; aucun changement de base Debian ni exclusion.

Le Dockerfile retire les bits setuid/setgid des fichiers de l'image, rend /app non modifiable et conserve l'utilisateur non-root. Le lanceur Linux refuse un UID effectif root et impose no_new_privs via prctl avant de remplacer le processus par Uvicorn, sans shell. Il échoue si la protection n'est pas confirmée. Cela réduit les possibilités d'élévation de privilèges via exec, sans corriger les CVE ni garantir l'absence de toute forme d'élévation. Ne pas surcharger la commande de démarrage Railway. Le CI vérifie ces protections et ajoute un deuxième essai HTTP avec système en lecture seule, tmpfs limité, toutes les capabilities supprimées, 64 PID, 256 Mio et un vCPU. Ces restrictions supplémentaires de Docker ne sont pas déclarées actives sur Railway. Leur compatibilité réelle reste à vérifier.

La procédure [verification_railway.md](verification_railway.md) détaille les contrôles à réaliser dans un environnement privé séparé : branche, authentification, limites de ressources, métriques, proxy, journaux et DPA. Railway documente les journaux HTTP de l'edge indépendamment des journaux Uvicorn et une visibilité selon le forfait. Un test avec marqueurs fictifs est nécessaire ; la région européenne ne garantit pas la localisation de tous les traitements. La décision sur le budget, le forfait, le responsable du traitement et l'autorisation de publication appartient au propriétaire du projet.

### Étape 9 : premiers retours Railway, refus lisibles et préparation des audits récurrents

Le [CI 49562305601](https://github.com/Morgon123/carrieres-lu/actions/runs/49562305601) valide également le démarrage non-root et l'essai HTTP avec 256 Mio, un vCPU, système en lecture seule et capabilities supprimées. L'audit strict reste en échec sur les 47 occurrences HIGH Debian (zéro CRITICAL).

Le 15.12.2026, le propriétaire a confirmé le déploiement privé de développement sur Railway, l'authentification, les calculs fictifs, les exports PDF et Excel, la modification du champ nom dans le PDF et l'absence d'impact sur le service existant. Les deux marqueurs fictifs de confidentialité n'ont pas été retrouvés dans les journaux consultés. Il s'agit d'une observation rapportée, pas d'un audit exhaustif de l'infrastructure. Le test de charge réel est reporté (poste privé indisponible), les métriques et la vérification du proxy restent à effectuer. Le quota client reste désactivé.

Les refus applicatifs des POST (quota, concurrence, formulaire non accepté, erreur interne) présentent désormais une page HTML en français si le client demande du HTML ; les clients HTTP ordinaires reçoivent du texte. Les statuts, Retry-After et Cache-Control sont conservés. Pas de réémission automatique, de stockage ou de réaffichage des valeurs saisies dans ces pages. Le retour navigateur peut restaurer la saisie, mais ce n'est pas garanti. Les refus Uvicorn et du proxy avant l'application ne bénéficient pas de ce modèle.

Le [projet de notice RGPD](notice_confidentialite_publique_projet.md) reste hors interface. L'identité du responsable, la base juridique, les contrats et transferts, les délais de conservation et les modalités des droits sont à valider. Aucun renseignement personnel du propriétaire n'a été ajouté.

Le workflow d'audit comporte désormais une planification le lundi à 05h37 UTC ; Dependabot propose des mises à jour hebdomadaires des dépendances Python, de Docker et des Actions GitHub. Ces fichiers restent sur la branche de développement : GitHub ne déclenche la planification et ne lit la configuration Dependabot que depuis la branche par défaut. Ils ne sont donc pas actifs à ce stade. Avant promotion, vérifier la cohérence des deux requirements, pip check, l'intégralité des tests et les audits pour chaque proposition. Pas de fusion ni de déploiement automatique de mises à jour. Les audits périodiques peuvent être retardés ou suspendus par GitHub ; vérifier les notifications et l'état des exécutions. Références : [événement schedule](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), [configuration Dependabot](https://docs.github.com/en/code-security/concepts/supply-chain-security/about-the-dependabot-yml-file).

### Étape 10 : préparation du mode bêta publique, verrouillé

Le [CI 49565982409](https://github.com/Morgon123/carrieres-lu/actions/runs/49565982409) valide les pages de refus et les tests du conteneur restreint. Le mode privé de développement reste inchangé.

Le module `app/publication.py` prépare un chemin `public-beta`, mais le verrou de code `PUBLICATION_AUTORISEE = False` interdit toute activation par les seules variables d'environnement. Même une configuration complète renvoie 503 sur toutes les routes (healthcheck compris). Ce verrou ne doit être levé qu'après validation explicite du propriétaire, des contrôles de sécurité, de la notice réellement intégrée et du déploiement.

La configuration candidate, **à ne pas appliquer maintenant**, exige simultanément :

- `CARRIERES_MODE=public-beta` et `CARRIERES_PROXY=railway-edge` ;
- variables Railway de projet, environnement et service présentes ; correspondance exacte avec `CARRIERES_PUBLIC_ENVIRONMENT_ID` et `CARRIERES_PUBLIC_SERVICE_ID` ;
- `CARRIERES_PUBLIC_HOST` : domaine DNS unique en minuscules sans protocole, port ou chemin ;
- absence des identifiants privés (éviter la réutilisation accidentelle de la configuration de test) ;
- verrou de publication autorisé dans le code après revue.

En mode candidat, les requêtes utilisent exclusivement le Host attendu (sauf GET /health pour la sonde Railway). Les POST doivent provenir de l'origine HTTPS attendue ; le cas Origin absent ou null est accepté uniquement avec Sec-Fetch-Site: same-origin, notamment pour les formulaires natifs sous Referrer-Policy: no-referrer. Voir [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy). Les POST d'origine étrangère sont refusés (403), le quota client et le budget global restent obligatoires. Ces en-têtes limitent les soumissions intersites dans le navigateur, mais sont falsifiables par un client HTTP autonome ; ils n'authentifient ni le proxy ni le client. Le contrôle Host n'empêche pas à lui seul un accès direct. Vérifier la topologie réseau, le proxy, HTTPS et les navigateurs réels avant toute ouverture.

La bêta conserve noindex, nofollow et no-store ; noindex n'est pas une restriction d'accès. Les tests simulent l'autorisation uniquement en mémoire et vérifient séparément le verrou réel, les configurations incomplètes, les origines, le quota et les trois routes. La notice actuelle reste celle du test privé ; elle devra être remplacée ou adaptée au mode public avant de lever le verrou.

La première bêta doit être un service distinct, dans un environnement isolé, sans héritage d'identifiants ni de réseau non maîtrisé, avec domaine dédié, budget accepté et procédure d'arrêt testée. Pour fermer une bêta future, désactiver son domaine public et arrêter son service ou rétablir un build verrouillé ; ne pas intervenir sur main ou release/0.1. La publication ne fait pas partie de cette étape.

### Étape 11 : revue applicative

La [revue du 16.12.2026](revue_securite_applicative.md) examine les frontières de saisie, l'accès, les exports, les parcours de calcul et les risques résiduels. Le conteneur ferme désormais l'accès par défaut même hors Railway. Les POST intersites sont refusés aussi en privé/local si les en-têtes navigateur indiquent une origine étrangère ; les formulaires ambigus, les échappements invalides et les caractères de contrôle sont refusés. Les tests de régression couvrent également les chaînes assimilables à des formules Excel, le balisage HTML/PDF, l'authentification ambiguë et les dates extrêmes. Le mode bêta reste verrouillé. Vérifier le CI du commit effectivement déployé avant les prochains essais Railway.

### Étape 12 : statut indépendant et analyse de licéité

Le 16.12.2026, le propriétaire a confirmé le statut de projet privé indépendant. Le [projet d'analyse de l'intérêt légitime](analyse_interet_legitime.md) distingue les finalités de simulation, d'export, de sécurité, de journalisation et de respect des obligations RGPD. Le [projet de notice](notice_confidentialite_publique_projet.md) a été adapté en conséquence. La base envisagée pour les simulations et la sécurité est l'art. 6(1)(f), sous réserve de nécessité et de mise en balance ; les obligations RGPD applicables relèvent de l'art. 6(1)(c). Aucune validation définitive, ni publication de coordonnées personnelles. Les simulations sur dossiers identifiables de tiers, notamment en contexte RH communal, restent à arbitrer séparément ; recommandation initiale : limiter la bêta aux simulations personnelles, fictives ou effectivement anonymes. Le périmètre et les champs publics restent à décider avec le propriétaire.

Le [CI 49743959052](https://github.com/Morgon123/carrieres-lu/actions/runs/49743959052) confirme la réussite des tests applicatifs, Chromium et conteneurs, y compris le refus par défaut sans configuration. L'[audit 49743959027](https://github.com/Morgon123/carrieres-lu/actions/runs/49743959027) reste en échec : 49 occurrences HIGH, zéro CRITICAL, 13 CVE distinctes. Les deux nouveaux identifiants par rapport au relevé précédent sont CVE-2026-91094 (dpkg) et CVE-2026-119586 (SQLite). Leur présence et leur exploitabilité doivent être examinées ; aucun contournement du scanner. Le nombre de tests réussis est de 105. Aucun changement de code d'accès, du service Railway, de main ou release/0.1 à cette étape.

### Étape 13 : identifiants locaux (branche de fonctionnalité)

Décision du 16.12.2026 : moteur serveur conservé, noms et employeurs exclusivement dans le navigateur. Voir [architecture, exports et validation](identifiants_locaux.md). Les trois POST n'acceptent plus de champs nom/employeur non vides et l'interface ne les transmet pas. La personnalisation des documents se fait localement avec deux bundles épinglés, sans CDN, sans stockage de la saisie dans les API de stockage navigateur. Les dates restent des données potentiellement personnelles.

Les tests Python (106) ont réussi sur la branche de fonctionnalité. Les premiers tests Chromium avec interception simulée ont révélé un refus 403 du formulaire natif sans JS (Origin null, Sec-Fetch-Site absent dans la requête simulée). Le test a été migré vers Uvicorn local réel et contrôle des requêtes sortantes. La validation des téléchargements personnalisés et du conteneur doit être confirmée sur le commit candidat. Les nouvelles bibliothèques et leurs composants embarqués doivent être évalués avant publication. Ne pas promouvoir vers la branche de développement Railway tant que les tests fonctionnels ne sont pas concluants ; ne jamais lever le verrou public à cette étape.

### Étapes 14–15 : intégration, validation Railway et revue des dépendances

Le [CI 49747702396](https://github.com/Morgon123/carrieres-lu/actions/runs/49747702396) a validé 106 tests, les téléchargements personnalisés en Chromium avec absence des identifiants dans les POST, ainsi que les conteneurs standard, restreint et non configuré. RAM du conteneur restreint : 54,25 Mio après essai (ni pic, ni mesure Railway). La branche phase-1-public-security a été avancée sans réécriture vers 57a094a ; le [CI 49748067585](https://github.com/Morgon123/carrieres-lu/actions/runs/49748067585) est également réussi. Main et release/0.1 restent inchangés.

Le 16.12.2026, le propriétaire a confirmé sept vérifications sur Railway privé : champs nom/employeur, affichage des résultats, PDF personnalisé, champ nom PDF éditable, Excel personnalisé, effacement des identifiants, maintien des libellés après une erreur de validation. Ces vérifications fonctionnelles complètent les tests réseau automatisés ; elles ne constituent pas une mesure de charge ou une validation du proxy Railway.

La [revue des dépendances](revue_dependances.md) confronte les 13 CVE Debian distinctes (49 HIGH, zéro CRITICAL) aux avis du Debian Security Tracker et examine les bibliothèques JavaScript. Les vulnérabilités recensées de fflate sont corrigées dans la version épinglée 0.8.4 ; les versions effectivement incorporées dans le bundle pdf-lib et leurs licences restent à confirmer. Un contrôle npm complémentaire du graphe déclaré, sans installation de code ni scripts npm, est ajouté au CI. Le scanner Debian reste bloquant sans exception. Tester une image minimale séparément, sans masquer les résultats. Les mesures Railway de ressources et de proxy et la notice finale restent nécessaires. Le verrou public est fermé.

### Étapes 16–18 : Alpine et validation Railway

L'[expérience de runtimes minimaux](runtime_minimal.md) a conduit à retenir Alpine 3.25 avec Python 3.12.16 pour les tests privés, plutôt que Debian Bookworm, Trixie ou Distroless. Le commit 48720d3 est intégré à phase-1-public-security. Les [tests 49754258086](https://github.com/Morgon123/carrieres-lu/actions/runs/49754258086) et l'[audit 49754257943](https://github.com/Morgon123/carrieres-lu/actions/runs/49754257943) sont réussis : 106 tests, navigateur, conteneurs, Trivy HIGH/CRITICAL, SecDB officiel, Python et npm. L'avertissement de couverture Trivy Alpine 3.25 et les avis résiduels (BusyBox, SQLite, Expat embarqué, autres bibliothèques natives) restent à examiner ; zéro résultat n'est pas une garantie.

Le 16.12.2026, le propriétaire a confirmé six vérifications sur Railway privé : déploiement Alpine réussi, authentification, calcul, PDF et Excel avec identifiants locaux, service de production inchangé. Tests de charge et proxy, métriques, vérification contractuelle de l'hébergeur et notice définitive restent ouverts. Le mode privé reste imposé ; le quota client reste désactivé jusqu'à l'essai du proxy. Le retour arrière Debian est le commit fb469e5.

La liste officielle des [versions Python](https://www.python.org/getit/source/) indique que 3.12.16 demeure la dernière version 3.12 publiée ; la mention Expat 2.10.0 dans son [changelog](https://docs.python.org/3.12/whatsnew/changelog.html) relève de la prochaine version, pas de 3.12.16. [Python 3.14.11](https://docs.python.org/3.14/whatsnew/changelog.html), publié le 08.12.2026, intègre Expat 2.11.0. Évaluer ce runtime sur une branche séparée, sans modifier la version Alpine validée ni maintenir de patch Python local. Exiger les mêmes tests et audits ainsi que la vérification effective de la version Expat. Aucun déploiement de cette nouvelle candidate sans validation.

### Étapes 19–21 : Python 3.14 validé et conditions d'utilisation

Le [runtime Python 3.14.11 sans pip](runtime_python314.md) a été promu au commit 5e49b7c, avec Expat 2.11.0. Les tests et audits du commit promu ont réussi. Le 16.12.2026, le propriétaire a indiqué que tout semblait fonctionner dans le déploiement Railway privé. Les métriques et la chaîne proxy restent à tester.

Le projet est un simulateur privé indépendant, non officiel, à des fins de simulation, de formation et de test. La nouvelle page `/conditions-utilisation` précise cette destination, la date des règles (1er août 2026), les limites, la portée indicative des résultats, l'interdiction de saisir des dossiers réels identifiables de tiers et les précautions de confidentialité. Aucune exclusion générale de responsabilité ni garantie de conformité. L'avertissement commun reste affiché une fois sur la page interactive ; une mention distincte est prévue pour l'impression directe du résultat. Le PDF conserve son avertissement sur chaque page ; les deux feuilles Excel portent une mention visible en tête, l'avertissement détaillé existant et un pied de page imprimé. Les identifiants restent traités localement. Les règles du moteur et la date de référence ne changent pas.

Les textes et exports ont été validés sur feature/conditions-utilisation : [tests 49757039157](https://github.com/Morgon123/carrieres-lu/actions/runs/49757039157) (108 tests sur le runner et 108 dans Alpine, Chromium, exports personnalisés, conteneurs standard et restreint) et [audit 49757038992](https://github.com/Morgon123/carrieres-lu/actions/runs/49757038992) réussis. RAM après essai restreint : 57,05 Mio (instantané CI, non pic). Promotion autorisée pour la préproduction privée uniquement. Tests réalisés : route et authentification, cohérence des textes, place disponible dans le pied de page PDF, présence de l'avertissement sur les fiches longues, mentions Excel et maintien après personnalisation locale en Chromium. La notice RGPD publique reste un projet : identité/contact du responsable, bases juridiques, contrats/transferts/conservation Railway et autres contrôles doivent être validés. Aucune publication de coordonnées privées dans GitHub. Les conditions ne dispensent pas des obligations du responsable et ne rendent pas les données anonymes. Le verrou public reste fermé.

### Étape 22 : conditions intégrées et dossier RGPD/hébergement

Les conditions et avertissements validés ont été intégrés à phase-1-public-security (2de5c42). Le [dossier RGPD et hébergement](dossier_rgpd_hebergement.md) rassemble les vérifications du DPA, des transferts et sous-traitants, des journaux, un projet de demande de renseignements à Railway, un registre préparatoire et des procédures pour les droits et incidents. Les durées de visibilité des journaux ne sont pas assimilées à des délais garantis d'effacement. La demande n'a pas été envoyée ; les réponses propres au compte, le forfait, la région et les coordonnées publiques du responsable restent à confirmer. Les coordonnées ne doivent pas être commises dans le dépôt. La notice provisoire reste en place ; aucun changement de mode, de proxy ou de verrou public.

### Étape 23 : forfait Hobby et notice configurable

L'exploitant a choisi le forfait Hobby, prévoit de créer une adresse dédiée et n'a pas encore choisi le domaine public. Le [dossier RGPD](dossier_rgpd_hebergement.md#6-choix-de-lexploitant-et-préparation-de-la-notice) détaille les variables d'exécution, le contact à créer et les confirmations attendues de Railway. Sept jours de visibilité des journaux Hobby ne constituent pas une garantie d'effacement. La notice publique préparée et son aperçu privé sont distincts de l'information provisoire. Le mode public exige en plus des autres contrôles une notice complète et explicitement approuvée ; aucune valeur d'environnement ne permet de lever le verrou source. Les tests de la bêta remplacent le verrou uniquement en mémoire lors des essais. Aucun contact réel ni changement Railway ; la branche feature/notice-configurable reste à valider avant promotion. L'approbation de la notice et l'ouverture restent deux décisions distinctes.

### Étape 24 : priorité à la bêta fermée

La notice configurable a réussi les [tests 49758399143](https://github.com/Morgon123/carrieres-lu/actions/runs/49758399143) (109 tests sur le runner et 109 dans Alpine, Chromium, conteneurs) et l'[audit 49758398992](https://github.com/Morgon123/carrieres-lu/actions/runs/49758398992) (Python, npm, Trivy et SecDB). Promotion vers development privé uniquement.

L'exploitant a créé son contact dédié et retient Railway Hobby provisoirement pour une bêta fermée avant choix de l'hébergeur définitif. Voir le [plan de bêta fermée](beta_fermee.md). Le contact n'est pas commis dans Git. La version publique de la notice reste non approuvée ; la protection Basic et le verrou source sont maintenus. Les confirmations relatives aux traitements effectifs, à l'information des testeurs, aux conditions d'hébergement et à la charge demeurent nécessaires, même en accès restreint. Le choix de l'hébergeur définitif et l'ouverture publique sont reportés. Préparer release/0.2 après validation fonctionnelle finale, sans déployer automatiquement un service supplémentaire.

### Étapes à réaliser avant toute ouverture

1. Configurer et tester la limitation par client au proxy de confiance ; vérifier les délais et limites de connexion au niveau du proxy, la consommation de ressources et les exports simultanés sur Railway. Ne pas faire confiance à une adresse IP fournie librement par le client.
2. Vérifier les journaux, télémétrie, métadonnées et durées de conservation chez l'hébergeur ; tester l'absence de données de dossier dans les journaux de préproduction.
3. Examiner les résultats des audits, traiter les vulnérabilités constatées ; compléter par une revue du code, des secrets, de la configuration HTTPS et du proxy. Mettre en place les audits périodiques et notifications de mises à jour lors de la promotion.
4. Notice de confidentialité : identifier le responsable, les finalités, la base juridique, les prestataires et les droits des personnes. Vérifier les conditions contractuelles et transferts du fournisseur.
5. Tests de charge et revue sécurité, budget plafond et alertes Railway, environnement de préproduction séparé.
6. Seulement après validation explicite : activer un mode public et déployer une bêta séparée. Ne pas modifier le service privé avant décision.

La version 0.1 reste une version privée de test et n'est pas une version auditée pour publication. Aucune donnée individuelle réelle ne doit être commise dans le dépôt.

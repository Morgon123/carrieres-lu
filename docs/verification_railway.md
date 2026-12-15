# Préproduction Railway — contrôle avant publication

Date de préparation : 15.12.2026. **Ne pas ouvrir le service au public.**
Cette procédure ne nécessite ni nouvelle base de données ni modification du service privé existant.
Tous les contrôles ci-dessous sont à réaliser sur des données fictives.

## 1. Créer un environnement de test séparé

- [ ] Dans le projet Railway, créer un environnement vide nommé `development` (ou utiliser celui déjà réservé aux tests).
- [ ] Ajouter uniquement le dépôt `Morgon123/carrieres-lu`, branche `phase-1-public-security`. Ne pas synchroniser vers production.
- [ ] Vérifier le commit affiché et conserver le Dockerfile racine ; ne pas surcharger Start Command.
- [ ] Créer des identifiants de test uniques dans Variables : `CARRIERES_USER`, `CARRIERES_PASSWORD`, `CARRIERES_MODE=private`, `CARRIERES_PROXY=off`. Ne jamais réutiliser les identifiants de production.
- [ ] Configurer une seule réplique, une seule région européenne si disponible (Amsterdam), healthcheck `/health`, domaine HTTPS distinct. Pas de proxy TCP ni d'autre service, volume, base ou intermédiaire réseau non maîtrisé.
- [ ] Vérifier que le service répond 401 sans identifiants et fonctionne avec les identifiants de test. Vérifier la branche et le domaine du service existant sans les changer.

Les environnements sont prévus pour isoler les déploiements, mais un environnement dupliqué peut copier les secrets : privilégier un environnement vide. [Documentation Railway](https://docs.railway.com/environments).

## 2. Ressources et coûts

- [ ] Configurer les Replica Limits (Settings > Deploy). Point de départ proposé : 256 Mio et 1 vCPU, ou le plus proche seuil supérieur proposé par l'interface. Ajuster selon la mesure réelle, pas selon le seul instantané CI.
- [ ] Activer une alerte de consommation et définir un plafond mensuel adapté au budget réellement accepté. Un plafond dur peut arrêter **tous** les services du workspace concerné ; vérifier le périmètre et les autres projets avant de l'activer. Il ne faut pas présumer qu'il limite l'abonnement ou tous les autres frais.
- [ ] Laisser Serverless désactivé pendant l'essai afin de mesurer le service à chaud. Envisager ensuite un essai à froid pour vérifier les délais de démarrage et le healthcheck.

[Cost Control](https://docs.railway.com/pricing/cost-control) · [Metrics](https://docs.railway.com/observability/metrics).

## 3. Essai fonctionnel et de charge

Dans un clone de la branche, avec Python 3.12 et les dépendances de développement installées :

```bash
python tests/charge_http.py --url https://DOMAINE-DE-TEST --preproduction
```

- [ ] Vérifier le résultat : les trois routes répondent normalement, au moins un export concurrent réussit, les refus sont contrôlés, puis le service redevient disponible.
- [ ] Consulter les courbes mémoire/CPU et les redémarrages avant, pendant et après l'essai ; noter les valeurs observées (la fréquence d'échantillonnage peut manquer des pics).
- [ ] Tester dans le navigateur les deux statuts, un dossier avec un grand nombre de périodes et l'édition/enregistrement du champ nom dans le PDF.
- [ ] Si Railway permet une session SSH autorisée, vérifier le processus applicatif : `id`, `grep -E '^(Uid|CapEff|NoNewPrivs):' /proc/1/status`. Si PID 1 est un processus d'init, identifier le PID Uvicorn et contrôler celui-ci. Attendu : utilisateur non-root, CapEff nul, NoNewPrivs 1. Ne pas afficher les variables d'environnement.

Le CI expérimente aussi un système de fichiers en lecture seule, sans capabilities, et un plafond de processus. Ce sont des options Docker de test ; leur disponibilité sur Railway n'est pas établie. Ne pas prétendre qu'elles sont actives sur Railway.

## 4. Tester le quota client (après recharge du quota)

- [ ] Vérifier l'absence de TCP proxy et de chemin direct non maîtrisé sur le réseau privé.
- [ ] Activer `CARRIERES_PROXY=railway-edge` uniquement sur le service de test et redéployer.
- [ ] Depuis un poste autorisé, lancer :

```bash
python tests/verification_proxy.py --url https://DOMAINE-DE-TEST --preproduction
```

- [ ] Attendu : six 415 puis un 429 en moins de cinq secondes. Répéter depuis un deuxième accès internet indépendant et tester IPv4/IPv6 selon disponibilité. Vérifier que deux clients distincts disposent de quotas distincts.
- [ ] En cas de doute, remettre `CARRIERES_PROXY=off`. Ne pas publier sur la base de ce seul essai.

## 5. Journaux et protection des données

Railway enregistre des données d'exploitation indépendamment de la désactivation du journal d'accès Uvicorn (sorties applicatives, requêtes HTTP de l'edge, DNS et flux réseau). [Documentation des journaux](https://docs.railway.com/observability/logs) : durée de visibilité annoncée de 3 jours (Free), 7 (Trial/Hobby), 30 (Pro), jusqu'à 90 (Enterprise). Le changement de forfait peut rendre d'anciens journaux visibles à nouveau ; ne pas assimiler cette durée à un effacement physique garanti.

- [ ] Dans le formulaire, saisir un nom fictif unique (p. ex. `TEST-CONFIDENTIALITE-7F2C`) et un employeur fictif différent. Effectuer un calcul, exporter PDF et Excel, puis provoquer une erreur de validation normale. Ne pas mettre les marqueurs dans une URL.
- [ ] Dans Railway, examiner Deploy Logs, Network Logs et Observability sur la fenêtre de test. Rechercher les deux marqueurs, vérifier les champs détaillés des requêtes HTTP, les métadonnées et les traces. Attendu : aucun contenu de dossier ni identifiant Basic dans les journaux accessibles. Si un résultat est positif, arrêter les tests et traiter la fuite.
- [ ] Documenter les types de métadonnées réellement conservées, accès, durée de visibilité et délai d'effacement confirmé ; ne pas copier les journaux bruts dans GitHub.
- [ ] Vérifier le [DPA Railway](https://railway.com/legal/dpa), les [sous-traitants](https://trust.railway.com/item/subprocessors), les transferts et garanties applicables. Une région de calcul en Europe ne suffit pas à démontrer que l'edge, les journaux ou toutes les opérations du fournisseur restent dans l'UE.
- [ ] Identifier le responsable du traitement, les coordonnées, la base juridique et les modalités d'exercice des droits. Préparer et valider la notice complète avant publication.

## 6. Décision

- [ ] CI et audit de sécurité revus ; aucune vulnérabilité critique non traitée, décision motivée pour chaque autre risque résiduel, vérification des avis de sécurité.
- [ ] Validation métier des carrières, limites du simulateur et politique de mise à jour des bases légales.
- [ ] Protection amont, quotas, coût, isolation, confidentialité et tests Railway validés.
- [ ] Autorisation explicite du propriétaire du projet pour une bêta publique séparée.

En cas d'échec, conserver le mode privé. L'environnement existant sur main et la référence release/0.1 restent intacts.

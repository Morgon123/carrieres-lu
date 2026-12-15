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

### Étapes à réaliser avant toute ouverture

1. Limitation de débit tenant compte du proxy de confiance ; limites de concurrence et délais de requête ; tester les exports simultanés et les requêtes lentes. Ne pas faire confiance à une adresse IP fournie librement par le client.
2. Minimisation des données : nom et employeur facultatifs, information sur l'absence de stockage des dossiers, vérification des journaux, télémétrie et durées de conservation chez l'hébergeur.
3. Vérification des dépendances et vulnérabilités, verrouillage des versions testées, analyse des images Docker et du code ; gestion des secrets, HTTPS et configuration du proxy.
4. Notice de confidentialité : identifier le responsable, les finalités, la base juridique, les prestataires et les droits des personnes. Vérifier les conditions contractuelles et transferts du fournisseur.
5. Tests de charge et revue sécurité, budget plafond et alertes Railway, environnement de préproduction séparé.
6. Seulement après validation explicite : activer un mode public et déployer une bêta séparée. Ne pas modifier le service privé avant décision.

La version 0.1 reste une version privée de test et n'est pas une version auditée pour publication. Aucune donnée individuelle réelle ne doit être commise dans le dépôt.

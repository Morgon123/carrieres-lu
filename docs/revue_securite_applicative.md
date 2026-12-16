# Revue de sécurité applicative — 16.12.2026

Périmètre : branche phase-1-public-security, interface FastAPI/Jinja2, frontières HTTP, validation, moteur, exports PDF/XLSX et paramètres d'accès. Revue ciblée du code et tests de régression ; pas un test d'intrusion indépendant ni une certification. Aucun dossier réel ni service public testé.

## Constats et corrections

| Domaine | Constat | Mesure |
|---|---|---|
| Accès | Le verrou de publication interdit le mode public-beta même avec des variables complètes. Un conteneur lancé hors Railway sans configuration pouvait adopter le mode local. | Docker impose désormais private par défaut ; absence d'identifiants = 503. Le lancement Python local reste autorisé pour le développement sur boucle locale uniquement. |
| Authentification | Basic avec comparaison constante et budget global d'échecs ; en-têtes ambigus ou excessifs non explicitement contrôlés. | Une seule valeur Authorization, 4096 caractères au maximum. HTTPS obligatoire chez l'hébergeur. |
| Soumissions intersites | Le contrôle d'origine prévu pour la bêta ne couvrait pas les modes privé/local. | Refus des POST portant des indications navigateur intersites ou une origine étrangère ; Origin null seulement avec same-origin. Requêtes sans ces en-têtes encore admises dans les modes privé/local pour les scripts. Ce n'est pas une authentification des clients HTTP ni une protection universelle des anciens navigateurs. |
| Validation HTTP | Taille, durée et nombre de champs bornés ; un scalaire pouvait être dupliqué, une clé inconnue ignorée, un échappement % mal formé accepté. | Liste explicite des clés, unicité des scalaires, syntaxe percent-encoding stricte. Les champs répétables de périodes restent permis. |
| Caractères de contrôle | Valeurs susceptibles de faire échouer la sérialisation XLSX/PDF ou de produire des sorties invalides. | Refus 422 des caractères C0/C1, DEL, U+FFFE et U+FFFF dans les valeurs. Les accents et caractères ordinaires restent acceptés ; le champ PDF conserve ses limites de police. |
| HTML | Templates Jinja2 avec échappement, aucune interpolation de valeurs en JavaScript dans la page examinée. Les libellés JavaScript sont fixes ; liens issus du catalogue et non des champs. | Test avec marqueurs HTML et attributs de script, maintien de la CSP et de no-store. |
| Excel | La fonction ecrire force le type texte des chaînes, y compris les formules apparentes. | Tests par réouverture des classeurs : noms et employeurs restent des chaînes, aucune cellule de formule. |
| PDF | Paragraphes échappés, champ AcroForm créé via ReportLab, liens issus du catalogue HTTPS. | Tests de conservation littérale du nom et absence d'action JavaScript/Launch dans les annotations de l'export de test. |
| Calcul | Événements progressant dans des grilles statutaires finies, pas de boucle mensuelle non bornée par les grilles dans les parcours examinés. | Tests des dates extrêmes et de la reprise du service ; ne pas assimiler à une preuve d'exhaustivité. |
| Confidentialité | Pas de stockage permanent des dossiers, exports en mémoire ; traitement des erreurs inattendues avec référence aléatoire. | Régression avec marqueurs fictifs ; contrôle Railway réel limité aux journaux accessibles déjà consultés. |

## Risques résiduels et critères de publication

- L'audit strict de Debian reste en échec : 47 occurrences HIGH, zéro CRITICAL au dernier relevé. Les protections non-root/no_new_privs ne corrigent pas les bibliothèques. Examiner les avis éditeurs et les dépendances réellement atteignables ; pas d'exception automatique.
- L'origine des en-têtes de l'edge Railway n'est pas démontrée par les tests ASGI. Les en-têtes Host, Origin et Sec-Fetch-Site ne sont pas un mécanisme d'authentification réseau. Tester les navigateurs réellement utilisés, le proxy et les chemins directs. La compatibilité avec d'anciens navigateurs et des proxies non Railway n'est pas garantie.
- Les limites globales et par client n'arrêtent pas une saturation distribuée, les connexions lentes avant l'application ou les abus au niveau de l'edge. Le délai de lecture n'est pas un délai d'exécution interruptible. Prévoir protection amont et plafond de coûts.
- Le passage à un service public exige une revue de la notice réellement intégrée, l'identité du responsable, les bases juridiques, les contrats et les transferts, les journaux et la procédure de droits.
- La validité juridique complète des 34 sous-groupes reste distincte de la sécurité informatique.
- Les tests ne couvrent pas toutes les vulnérabilités des bibliothèques, toutes les configurations et tous les navigateurs. Une revue indépendante est souhaitable avant utilisation administrative avec des données personnelles réelles.

## Vérification

Les tests de la revue sont dans `tests/test_revue_securite.py`. Le workflow standard vérifie aussi le navigateur Chromium, les exports HTTP, le conteneur restreint et le conteneur non configuré. Consulter les résultats sur le SHA exact du build de préproduction avant promotion.

Le verrou public reste fermé. Aucun changement de main, release/0.1 ou de la configuration Railway.

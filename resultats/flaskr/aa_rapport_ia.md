# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne (ms)      | 17.1 ms | 16.2 ms | -0.9 % |
| p95 (ms)          | 64.0 ms | 48.0 ms | -25.0 % |
| débit (rps)       | 56.7 rps| 56.64 rps| -0.1 % |
| taux d’erreur (%) | 0.0 %   | 0.0 %   | 0.0 % |

## Regressions détectées  

Aucune régression n’a été relevée.  

## Goulots d'étranglement  

| endpoint | part du temps total | p95 (ms) v1 | p95 (ms) v2 | remarque |
|----------|---------------------|------------|------------|----------|
| GET /    | 57.3 % (v2) (56.3 % v1) | 67.8 ms | 49.0 ms | reste le principal consommateur de temps malgré l’amélioration. |

## Variations écartées (bruit)  

- **GET /** : légère hausse du p50 (+5.3 %) mais < 5 ms, p‑value 0.00712 > 0.002 → bruit.  
- **GET /auth/login** : amélioration du p95 (-9.1 %) avec p‑value très significative → pas de régression.  
- **GET /auth/register** : amélioration du p95 (-42.3 %) avec p‑value 0.000967 < 0.002 → pas de régression.  
- **GET /create** : amélioration du p95 (-32.8 %) avec p‑value 0.0121 > 0.002 → pas de régression.  
- **POST /create** : amélioration du p95 (-22.6 %) avec p‑value 0.985 → pas de régression.  

## Recommandations  

- Vérifier que le serveur Flask de développement reste isolé pendant les tests afin d’éviter tout bruit extérieur.  
- Optimiser le endpoint **GET /** (lecture des articles) qui reste le principal consommateur de temps, par exemple en ajoutant du caching ou en améliorant les requêtes SQLite.  

## Limites de cette analyse  

- L’analyse repose uniquement sur les métriques collectées lors d’un seul run de test de charge ; aucune réplication n’a été effectuée.  
- Les variations inférieures à 5 ms ou avec p‑value > 0.002 sont considérées comme du bruit, mais pourraient masquer de petites régressions sous‑jacentes.  
- Aucun test de charge sous charge maximale ou de stress prolongé n’a été réalisé.
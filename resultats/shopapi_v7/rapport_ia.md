# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée : régressions critiques détectées.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|---|---|---|---|
| moyenne (ms) | 7.1 ms | 20.4 ms | +188 % |
| p95 (ms) | 21.0 ms | 68.0 ms | **+223.8 %** |
| débit (rps) | 63.8 rps | 58.07 rps | **‑9.0 %** |
| taux d’erreur (%) | 0.0 % | 0.22 % | +0.22 pts |

## Regessions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|---|---|---|---|---|---|---|
| GET /orders/{user_id} | latence | p95_ms | 9.0 ms | 83.0 ms | +822.2 % | critique |
| GET /products | latence | p99_ms | 10.0 ms | 346.9 ms | +3369.0 % | critique |
| GET /users/{id} | latence | p95_ms | 7.0 ms | 49.0 ms | +600.0 % | critique |
| GET /products/{id} | latence | p95_ms | 12.0 ms | 14.0 ms | +16.7 % | mineure |

*Explications*  
- **GET /orders/{user_id}** : p95 passe de 9 ms à 83 ms (+822 %). Cause probable : modification de la requête entraînant un accès DB beaucoup plus lourd ou un appel réseau supplémentaire.  
- **GET /products** : p99 grimpe de 10 ms à 346.9 ms (+3369 %). Cause probable : introduction d’un goulot de contention (ex. lock DB ou cache) créant de rares réponses très lentes.  
- **GET /users/{id}** : p95 passe de 7 ms à 49 ms (+600 %). Cause probable : récupération de données utilisateur plus lourde (jointures supplémentaires ou appel à un service externe).  
- **GET /products/{id}** : légère hausse de p95 (+16.7 %). Cause probable : ajout d’une validation ou d’un calcul supplémentaire sur le produit demandé.  

## Goulots d’étranglement  

| endpoint | part du temps total (%) | p95 (ms) | remarques |
|---|---|---|---|
| GET /orders/{user_id} | 34.8 % | 83 ms | contribution majeure au temps cumulé de v2 |
| GET /users/{id} | 19.7 % | 49 ms | deuxième contributeur important |

## Variations écartées (bruit)  

- **GET /categories** : aucune différence statistiquement significative (p‑value 0.128).  
- **GET /search** : variations faibles et non significatives (p‑value 0.651), p99 stable.  
- **POST /checkout** : légère hausse du taux d’erreur (+1.91 pts) mais Fisher p‑value = 0.0082 > 0.00143, latence non significative.  

## Recommandations  

1. Analyser les requêtes SQL ou les appels externes des endpoints **GET /orders/{user_id}**, **GET /users/{id}** et **GET /products/{id}** pour identifier les nouvelles charges.  
2. Investiguer la cause de la queue lente sur **GET /products** (verrouillage, contention de cache ou problème de pagination).  

## Limites de cette analyse  

- Les mesures proviennent d’un seul test de charge ; la variabilité entre exécutions n’est pas prise en compte.  
- Les seuils de signification (p‑value 0.00143) sont stricts ; des effets plus subtils pourraient rester non détectés.  
- Les causes indiquées sont des hypothèses basées sur les métriques observées, aucune instrumentation détaillée n’a été fournie.
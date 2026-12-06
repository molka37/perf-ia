# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée en l’état : régressions critiques de latence et taux d’erreur élevé.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| moyenne (ms) | 7.1 | 20.4 | +188.7 % |
| p50 (ms) | 5.0 | 10.0 | +100.0 % |
| p95 (ms) | 21.0 | 68.0 | **+223.8 %** |
| p99 (ms) | 25.1 | 84.0 | +234.7 % |
| max (ms) | 31 | 404 | +1203.2 % |
| débit (rps) | 63.8 | 58.07 | -9.0 % |
| taux d’erreur (%) | 0.0 | 0.22 | +0.22 pts |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| GET /orders/{user_id} | latence | p95 (ms) | 9 | 83 | +822.2 % | critique |
| GET /products | latence | p99 (ms) | 10.0 | 346.9 | +3369.0 % | critique |
| GET /products/{id} | latence | p50 (ms) | 3 | 11 | +266.7 % | critique |
| GET /users/{id} | latence | p95 (ms) | 7 | 49 | +600.0 % | critique |

**Explications**  
- **GET /orders/{user_id}** : hausse massive du p95 confirmée (p‑value = 2.18e‑123). *Cause probable* : requête SQL ou appel de service beaucoup plus coûteux dans v2.  
- **GET /products** : p99 passe de 10 ms à 346.9 ms, queue de requêtes très lente (queue_fisher p‑value = 4.02e‑07). *Cause probable* : nouvelle logique de filtrage/agrégation créant une file de traitements longs.  
- **GET /products/{id}** : p50 triple (3 ms → 11 ms, p‑value = 5.11e‑130). *Cause probable* : récupération détaillée dépendante d’une requête supplémentaire ou d’un cache manquant.  
- **GET /users/{id}** : p95 passe de 7 ms à 49 ms (p‑value = 3.59e‑124). *Cause probable* : enrichissement du profil utilisateur avec appels à plusieurs services.  

## Goulots d'étranglement  

- **GET /orders/{user_id}** – part du temps cumulé : **34.8 %**, p95 = 83 ms.  
- **GET /users/{id}** – part du temps cumulé : **19.7 %**, p95 = 49 ms.  
- **POST /checkout** – taux d’erreur : **1.91 %** (7 erreurs), les autres endpoints restent à 0 %.  

## Variations écartées (bruit)  

- GET /categories : aucune différence statistiquement significative.  
- GET /search : variations de latence non significatives.  
- POST /checkout : hausse du taux d’erreur non significative, latence stable.  
- GET /products : hausse du p95 de +12.5 % non significative (p = 0.0029 > 0.00143).  

## Recommandations  

1. Analyser les requêtes SQL ou les appels de services associés aux endpoints **GET /orders/{user_id}**, **GET /products/{id}** et **GET /users/{id}** pour identifier les nouveaux coûts.  
2. Inspecter la logique de filtrage/agrégation du endpoint **GET /products** qui crée une queue de requêtes lentes.  
3. Vérifier la configuration du cache et les dépendances externes du **POST /checkout** afin de réduire le taux d’erreur observé.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; aucune réplication n’a été effectuée.  
- Le seuil de signification statistique a été fixé à 0.00143, ce qui peut exclure certaines variations marginales.  
- Les causes indiquées restent des hypothèses (« cause probable ») non confirmées par profilage détaillé.
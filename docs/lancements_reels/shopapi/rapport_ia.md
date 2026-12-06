# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée ; des régressions critiques de latence et une hausse du taux d’erreur ont été détectées.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| moyenne (ms) | 10.3 | 25.9 | +151.4 % |
| p95 (ms) | 24.0 | 84.0 | +250.0 % |
| débit (rps) | 60.45 | 53.8 | -11.0 % |
| taux d’erreur (%) | 0.0 | 0.31 | +0.31 % |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| GET /orders/{user_id} | latence | p95_ms | 19.0 | 108.2 | +469.5 % | critique |
| GET /products | latence | p99_ms | 19.0 | 374.4 | +1870.5 % | critique |
| GET /products/{id} | latence | p95_ms | 16.6 | 24.0 | +44.6 % | majeure |
| GET /users/{id} | latence | p95_ms | 13.0 | 52.0 | +300.0 % | critique |

*Explications*  
- **/orders/{user_id}** : hausse du p95 de +89.2 ms (Mann‑Whitney p‑value 9.77e‑118, cliffs Δ 1.0). Cause probable : requête SQL ou appel de service externe devenu beaucoup plus lent.  
- **/products** : p99 passe de 19 ms à 374.4 ms (+355.4 ms). Cause probable : accumulation de requêtes lentes (cache manquant ou contention thread‑pool).  
- **/products/{id}** : p95 augmente de +7.4 ms. Cause probable : jointure supplémentaire dans la logique de récupération.  
- **/users/{id}** : p95 monte de +39 ms. Cause probable : validation ou appel à un service externe ajouté.  

## Goulots d'étranglement  

| endpoint | part du temps total (%) | p95 (ms) | remarques |
|----------|------------------------|----------|-----------|
| GET /orders/{user_id} | 34.6 % (↑ de 11.3 % à 34.6 %) | 108.2 | goulet majeur, p95 très élevé |
| GET /users/{id} | 15.1 % (↑ de 8.3 % à 15.1 %) | 52.0 | contribution forte au temps total, p95 quadruple |

## Variations écartées (bruit)  

- **GET /categories** : Mann‑Whitney p‑value 0.0205 > 0.00143, cliffs Δ 0.088 < 0.33, variation < 5 ms → bruit.  
- **GET /search** : Mann‑Whitney p‑value 0.00449 > 0.00143, aucune hausse significative du p50, variation < seuil → bruit.  

## Recommandations  

1. Analyser les requêtes lentes de **/orders/{user_id}** et **/users/{id}** (logs DB, traces) pour identifier les appels coûteux introduits dans v2.  
2. Vérifier la présence ou l’absence de caches et la configuration du thread‑pool qui pourrait expliquer la queue lente sur **/products**.  
3. Relancer le test dans un environnement isolé afin d’exclure toute influence externe et confirmer les régressions.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; la variabilité environnementale n’est pas prise en compte.  
- Les causes indiquées restent des hypothèses (« cause probable ») non validées par des investigations supplémentaires.  
- Le taux d’erreur de 0.31 % (9 erreurs 500) n’est pas détaillé par endpoint, ce qui limite l’interprétation de son impact.
# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne (ms)      | 51.9 ms | 53.1 ms | - |
| p95 (ms)          | 108.0 ms| 117.0 ms| 8.3 % |
| débit (rps)       | 10.02 rps| 10.0 rps| -0.2 % |
| taux d’erreur (%)| 0.0 %   | 0.0 %   | 0.0 % |

## Regessions détectées  

Aucune régression statistiquement significative n’a été relevée.  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| – | – | – | – | – | – | – |

*Pas de régression à signaler.*  

## Goulots d’étranglement  

Aucun goulot d’étranglement notable n’a été identifié.  

## Variations écartées (bruit)  

- GET / (accueil) – p‑values > 0.001, cliffs_delta < 0.33, variations < ecart_min_latence_ms  
- GET /api/v2/images/ – Mann‑Whitney non significatif, queue test ne satisfait pas les critères de hausse du p99  
- GET /api/v2/pages/ (blog) – p‑values > 0.001, cliffs_delta < 0.33  
- GET /blog/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /blog/{article}/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /breads/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /breads/{pain}/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /locations/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /locations/{boulangerie}/ – p‑values > 0.001, cliffs_delta < 0.33  
- GET /search/?q= – p‑values > 0.001, cliffs_delta < 0.33  

## Recommandations  

1. Rerun le test de charge sur une machine dédiée pour éliminer toute influence environnementale.  
2. Surveiller les métriques de queue sur l’endpoint **/api/v2/images/** lors de futurs tests pour confirmer l’absence de régression.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test ; la variabilité environnementale n’est pas totalement contrôlée.  
- Les conclusions reposent sur les seuils statistiques définis (p‑value ≤ 0.001, cliffs_delta ≥ 0.33).  
- Aucun test de charge prolongé n’a été effectué pour explorer les comportements sous charge maximale.
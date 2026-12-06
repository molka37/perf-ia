# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1   | v2   | variation |
|-------------------|------|------|-----------|
| moyenne (ms)      | 7.1  | 7.2  |           |
| p50 (ms)          | 5.0  | 5.0  |           |
| p90 (ms)          | 15.0 | 17.0 |           |
| p95 (ms)          | 21.0 | 21.0 | 0.0 % |
| p99 (ms)          | 25.1 | 26.0 |           |
| max (ms)          | 31   | 34   |           |
| débit (rps)       | 63.8 | 62.97| -1.3 % |
| taux d’erreur (%)| 0.0  | 0.0  | 0.0 % |

## Regressions détectées  

Aucune régression n’a été détectée (tableau vide).  

## Goulots d'étranglement  

| endpoint          | part du temps total (%) | p95 (ms) | erreurs |
|-------------------|--------------------------|----------|----------|
| POST /checkout    | 33.3 % (v2)               | 21.0     | 0 |
| GET /products     | 15.5 % (v2)               | 21.0     | 0 |

*Ces deux endpoints restent les plus lourds du scénario, le checkout représentant plus d’un tiers du temps de réponse global.*  

## Variations écartées (bruit)  

- GET /categories : p50 +20 % (p‑value = 0.368) → bruit.  
- GET /orders/{user_id} : p99 -1 % (p = 0.56) → bruit.  
- GET /products : p95 -12,5 % / p99 -10 % (p‑value = 0.677) → bruit.  
- GET /products/{id} : p99 -7,1 % (p = 0.407) → bruit.  
- GET /search : p95 -12,5 % / p99 -12 % (p = 0.91) → bruit.  
- GET /users/{id} : aucune variation notable (p‑values > 0).  
- POST /checkout : p99 +5,6 % (p‑value = 0.793) → bruit.  

## Recommandations  

1. Réaliser un nouveau run de test dans un environnement contrôlé pour confirmer l’absence de régression.  
2. Surveiller particulièrement le endpoint **POST /checkout** en production, car il représente le plus gros pourcentage du temps de réponse.  
3. Analyser les logs serveur pour détecter d’éventuels goulots internes liés aux opérations de checkout.  

## Limites de cette analyse  

- Analyse basée sur un seul jeu de mesures ; la variabilité naturelle du système n’est pas entièrement capturée.  
- Les p‑values indiquent que les variations observées sont statistiquement non significatives, mais un second test pourrait révéler des tendances cachées.
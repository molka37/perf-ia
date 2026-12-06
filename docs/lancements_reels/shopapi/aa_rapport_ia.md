# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| moyenne (ms) | 10.3 | 11.0 | - |
| p95 (ms) | 24.0 | 25.0 | +4.2 % |
| débit (rps) | 60.45 | 59.42 | -1.7 % |
| taux d’erreur (%) | 0.0 | 0.0 | 0 % |

## Regessions détectées  

Aucune régression n’a été relevée (liste vide).  

## Goulots d'étranglement  

| endpoint | part du temps total (%) | p95 (ms) | erreurs |
|----------|------------------------|----------|----------|
| POST /checkout | 22.8 % | 32 ms | 0 |

*Cause probable* : le point de checkout reste le principal consommateur de temps malgré l’absence de régression significative.  

## Variations écartées (bruit)  

- GET /categories : +1,2 ms (p95) – bruit (cliffs Δ=0,141)  
- GET /orders/{user_id} : p95 identique – bruit (cliffs Δ=0,115)  
- GET /products : +1 ms (p50) – bruit (cliffs Δ=0,08)  
- GET /products/{id} : +0,4 ms (p95) – bruit (cliffs Δ=0,14)  
- GET /search : +3 ms (p95) – bruit (cliffs Δ=0,217)  
- GET /users/{id} : +0,6 ms (p95) – bruit (cliffs Δ=0,148)  
- POST /checkout : +2 ms (p95) – bruit (cliffs Δ=0,09)  

## Recommandations  

1. Rerun le test dans un environnement contrôlé pour confirmer l’absence de dégradation globale.  
2. Analyser le code du endpoint **POST /checkout** pour identifier d’éventuelles optimisations, car il reste le plus gros consommateur de temps.  

## Limites de cette analyse  

- Les variations inférieures à 5 ms ou avec un cliffs Δ < 0,33 sont considérées comme du bruit et ne sont pas approfondies.  
- Le test a été réalisé dans un environnement qui peut contenir des fluctuations non contrôlées ; d’où la recommandation de le relancer.
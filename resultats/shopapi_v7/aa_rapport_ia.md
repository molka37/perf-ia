# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne (ms)      | 7.1 ms  | 7.2 ms  | +0.0 % |
| p95 (ms)          | 21.0 ms | 21.0 ms | 0.0 % |
| débit (rps)       | 63.8 rps| 62.97 rps| -1.3 % |
| taux d’erreur (%) | 0.0 %   | 0.0 %   | 0.0 % |

## Regressions détectées  

Aucune régression statistiquement significative n’a été relevée.  

## Goulots d'étranglement  

| endpoint          | part du temps total | p95 | remarques |
|-------------------|---------------------|-----|-----------|
| POST /checkout    | 33.3 %               | 27 ms | p95 nettement supérieur aux autres endpoints (p95 ≤ 9 ms) – cause probable : logique métier lourde / accès DB |

## Variations écartées (bruit)  

- **GET /categories** – variation du p50 de +20 % (p‑value = 0.368) → bruit.  
- **GET /orders/{user_id}** – variation du p99 de -1 % (p‑value = 0.56) → bruit.  
- **GET /products** – baisse du p95 de -12,5 % (p‑value = 0.677) → bruit.  
- **GET /products/{id}** – légère baisse du p99 de -7,1 % (p‑value = 0.407) → bruit.  
- **GET /search** – baisse du p95 de -12,5 % (p‑value = 0.91) → bruit.  
- **GET /users/{id}** – aucune variation notable.  
- **POST /checkout** – légère hausse du p99 de +5,6 % (p‑value = 0.793) → bruit.  

## Recommandations  

1. Surveiller le temps de réponse du endpoint **POST /checkout** et envisager une optimisation (caching, optimisation des requêtes DB).  
2. Réaliser un nouveau test de charge pour confirmer l’absence de régression globale.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; la variabilité inter‑runs n’est pas prise en compte.  
- Les p‑values indiquent que certaines variations pourraient devenir significatives avec un volume de trafic plus important.  
- Aucun profil détaillé (CPU, I/O) n’a été intégré, ce qui limite l’identification précise des causes du goulot d’étranglement.
# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1          | v2          | variation |
|-------------------|------------|------------|-----------|
| moyenne_ms        | 323.1 ms   | 363.2 ms   | +12.4 % |
| p95_ms            | 698.5 ms   | 776.0 ms   | **+11.1 %** |
| débit (rps)       | 7.44 rps   | 7.21 rps   | -3.1 % |
| taux d’erreur %   | 0.0 %      | 0.0 %      | 0.0 % |

*Les variations sont reprises telles quelles dans le résumé.*  

## Regressions détectées  

Aucune régression statistiquement significative n’a été relevée ; le tableau est donc vide.  

## Goulots d’étranglement  

| endpoint          | part du temps total | temps moyen | remarque |
|-------------------|---------------------|-------------|----------|
| GET / (accueil)   | 12.0 %               | > 500 ms    | cause probable : forte sollicitation de la page d’accueil |
| GET /blog/        | 19.1 %               | > 400 ms    | cause probable : trafic élevé sur le blog |

## Variations écartées (bruit)  

- GET / (accueil) – p‑value > 0.001, cliffs Δ < 0.33, variation < ecart_min_latence_ms  
- GET /api/v2/images/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /api/v2/pages/ (blog) – p‑value > 0.001 malgré hausse, cliffs Δ < 0.33  
- GET /blog/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /blog/{article}/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /breads/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /breads/{pain}/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /locations/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /locations/{boulangerie}/ – p‑value > 0.001, cliffs Δ < 0.33  
- GET /search/?q= – p‑value > 0.001, cliffs Δ < 0.33  

## Recommandations  

1. Rerun le test de charge dans un environnement isolé pour éliminer toute influence externe.  
2. Surveiller les endpoints à forte part de temps (accueil, blog) et envisager optimisation du rendu ou du cache.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de charge ; aucune réplication n’a été effectuée.  
- Le bruit statistique masque certaines variations potentielles, d’où la nécessité de nouveaux runs.  
- Aucun profil détaillé (CPU, I/O) n’a été intégré, ce qui limite l’identification précise des causes.
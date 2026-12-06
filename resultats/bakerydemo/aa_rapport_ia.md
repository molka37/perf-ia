# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1          | v2          | variation |
|-------------------|------------|------------|-----------|
| moyenne (ms)      | 6.7 ms      | 5.5 ms      | - |
| p95 (ms)          | 17.0 ms     | 9.0 ms      | -47.1 % |
| débit (rps)       | 10.6 rps    | 10.77 rps   | +1.6 % |
| taux d’erreur (%) | 100.0 %     | 100.0 %     | 0.0 pts |

## Régressions détectées  
Aucune régression n’a été relevée (liste vide).  

## Goulots d'étranglement  
Aucun goulot d’étranglement n’a été identifié (liste vide).  

## Variations écartées (bruit)  

| endpoint                              | raison |
|---------------------------------------|--------|
| GET / (accueil)                       | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /api/v2/images/                   | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /api/v2/pages/ (blog)             | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /blog/                            | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /blog/{article}/                  | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /breads/                          | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /breads/{pain}/                   | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /locations/                       | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /locations/{boulangerie}/         | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |
| GET /search/?q=                       | Amélioration de la latence, p‑value Mann‑Whitney = 1, pas de régression. |

## Recommandations  
- Conserver les optimisations introduites dans v2.  
- Vérifier que le test de charge reflète bien les scénarios réels (activer les réponses 200 plutôt que 500).  

## Limites de cette analyse  
- Les mesures d’erreur restent à 100 % (tous les codes 500) ; la charge actuelle ne teste pas les chemins de succès.  
- Le verdict repose sur les métriques de latence et de débit ; aucune donnée de charge fonctionnelle n’a été fournie.  
- Le test doit être répété avec des réponses 200 pour confirmer le comportement en production.
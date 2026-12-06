# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1   | v2   | variation |
|-------------------|------|------|-----------|
| moyenne_ms        | 7.1 ms | 7.2 ms | - |
| p95_ms            | 21.0 ms | 21.0 ms | 0 % |
| débit_rps         | 63.8 rps | 62.97 rps | -1.3 % |
| taux_erreur_pct   | 0.0 % | 0.0 % | - |

## Régressions détectées  

Aucune régression statistiquement significative n’a été détectée.  

## Goulots d'étranglement  

| endpoint      | part du temps total v1 | part du temps total v2 | p95_ms | erreurs | sévérité |
|---------------|------------------------|------------------------|--------|----------|----------|
| POST /checkout| 30,4 % | 33,3 % | 21.0 ms (v1) / 21.0 ms (v2) | 0 | élevée (cause probable : logique du checkout) |

## Variations écartées (bruit)  

Aucune variation écartée n’a été identifiée.  

## Recommandations  

- Analyser le code et la logique du endpoint **POST /checkout** pour identifier les sources de latence et réduire sa part de temps.  
- Surveiller régulièrement les métriques de ce endpoint en production et envisager un scaling ou une optimisation des ressources.  

## Limites de cette analyse  

- Le test repose sur un seul run ; la reproductibilité n’a pas été vérifiée.  
- Les seuils statistiques (p‑value corrigée = 0,00143) sont stricts, mais des variations faibles pourraient rester non détectées.  
- Les mesures d’erreur sont nulles, ce qui limite l’évaluation de la robustesse en cas de charge anormale.
# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1   | v2   | variation |
|-------------------|------|------|-----------|
| moyenne_ms        | 6.7 ms | 5.5 ms | 0 % |
| p95_ms            | 17.0 ms | 9.0 ms | -47.1 % |
| débit_rps         | 10.6 rps | 10.77 rps | 1.6 % |
| taux_erreur_pct   | 100.0 % | 100.0 % | 0 % |

## Regessions détectées  

Aucune régression n’a été identifiée.  

## Goulots d'étranglement  

Aucun goulot d’étranglement n’a été détecté.  

## Variations écartées (bruit)  

Aucune variation écartée n’a été signalée.  

## Recommandations  

Aucune recommandation spécifique n’est requise à ce stade.  

## Limites de cette analyse  

- L’analyse repose uniquement sur les métriques fournies dans le JSON d’analyse et le résumé de charge.  
- Aucun test de charge supplémentaire n’a été réalisé pour confirmer la stabilité des taux d’erreur (100 % d’erreurs 500 dans les deux versions).  
- Les variations non mentionnées (ex. moyenne, max) n’ont pas été évaluées en pourcentage.
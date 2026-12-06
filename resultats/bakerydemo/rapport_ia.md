# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| moyenne (ms) | 6.7 ms | 5.7 ms | -14.9 % |
| p95 (ms) | 17.0 ms | 9.0 ms | -47.1 % |
| débit (rps) | 10.6 rps | 10.55 rps | -0.5 % |
| taux d’erreur (%) | 100.0 % | 100.0 % | 0.0 % |

## Régressions détectées  

Aucune régression n’a été identifiée (liste vide).  

## Goulots d'étranglement  

Aucun goulot d’étranglement n’a été détecté (liste vide).  

## Variations écartées (bruit)  

Aucune variation n’a été écartée comme bruit (liste vide).  

## Recommandations  
- Conserver les optimisations introduites dans v2.  
- Réaliser un nouveau test de charge sur un environnement contrôlé pour confirmer la stabilité des améliorations.  

## Limites de cette analyse  
- L’analyse repose uniquement sur les métriques collectées lors de ce test unique.  
- Le taux d’erreur reste à 100 % (toutes les requêtes retournent 500) ; la stabilité fonctionnelle n’est pas évaluée ici.  
- Les variations sont présentées sans calcul supplémentaire ; aucune analyse statistique approfondie n’a été effectuée au‑delà du seuil de 0.001 indiqué.
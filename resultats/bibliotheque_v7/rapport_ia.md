# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée en l’état : régressions critiques détectées.**  

## Chiffres clés  

| métrique          | v1 | v2 | variation |
|-------------------|----|----|-----------|
| moyenne_ms        | 5.8 ms | 17.5 ms | +201 % |
| p95_ms            | 9.0 ms | 48.0 ms | +433.3 % |
| débit (rps)       | 64.04 | 59.58 | -7.0 % |
| taux d’erreur %   | 0.0 % | 1.44 % | +1.44 pts |

*Les variations sont reprises telles qu’elles apparaissent dans le résumé.*  

## Régressions détectées  

| endpoint               | type    | métrique   | v1 | v2 | variation | sévérité |
|------------------------|---------|------------|----|----|-----------|----------|
| GET /api/recherche     | latence | p95_ms     | 9 ms | 42 ms | +366.7 % | critique |
| GET /api/statistiques  | latence | p95_ms     | 4 ms | 58 ms | +1350 % | critique |
| POST /api/emprunts     | erreurs | taux_erreur_pct | 0.0 % | 8.9 % | +8.9 pts | critique |

*Explications*  
- **GET /api/recherche** : p95 passe de 9 ms à 42 ms (+366 %). Cause probable : refonte du module de recherche probablement mal optimisée ou perte de cache.  
- **GET /api/statistiques** : p95 passe de 4 ms à 58 ms (+1350 %). Cause probable : nettoyage du code des statistiques ayant supprimé le cache ou introduit un goulot de base de données.  
- **POST /api/emprunts** : taux d’erreur passe de 0 % à 8.9 % (+8.9 points). Cause probable : nouvelle gestion des emprunts concurrents provoquant des blocages et des réponses 503.  

## Goulots d’étranglement  

- **GET /api/statistiques** – part du temps total : 43.2 % en v2, p95 = 58 ms (+1350 %), p99 = 66.5 ms (+1230 %).  
- **GET /api/recherche** – part du temps total : 32.2 % en v2, p95 = 42 ms (+366 %), p99 = 45 ms (+309 %).  
- **POST /api/emprunts** – taux d’erreur = 8.9 % en v2, p95 = 12 ms (+9 %).  

## Variations écartées (bruit)  

- **GET /api/livres** – variation minime (p90 +12 %) mais aucune hausse >10 % sur p95/p99.  
- **GET /api/livres/{livre_id}** – hausse modeste du p90 (+16.7 %) mais p95/p99 restent <10 %.  
- **GET /api/membres/{membre_id}** – variations limitées, pas de dépassement des seuils de sévérité.  

## Recommandations  

1. Analyser la nouvelle implémentation du module de recherche (profilage, vérification du cache).  
2. Revoir le code de génération des statistiques pour s’assurer que le cache est bien utilisé ou optimiser les requêtes DB.  
3. Inspecter la logique de verrouillage/concurrence dans `POST /api/emprunts`, vérifier les time‑outs et la gestion des erreurs 503.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul test de charge ; aucune réplication n’a été effectuée.  
- Le bruit statistique a été filtré selon les seuils définis, mais d’éventuelles variations non détectées peuvent subsister.  
- Les causes indiquées restent des hypothèses ; une investigation approfondie est nécessaire pour confirmer.
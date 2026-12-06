# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée ; des régressions critiques sont détectées.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| moyenne_ms | 5.8 ms | 17.5 ms | +200 % |
| p95_ms | 9.0 ms | 48.0 ms | +433.3 % |
| débit_rps | 64.04 rps | 59.58 rps | -7.0 % |
| taux_erreur_pct | 0.0 % | 1.44 % | +1.44 pts |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| GET /api/livres | latence | p90_ms | 8.0 ms | 9.0 ms | +12.5 % | mineure |
| GET /api/livres/{livre_id} | latence | p95_ms | 7.0 ms | 8.0 ms | +14.3 % | mineure |
| GET /api/membres/{membre_id} | latence | p95_ms | 7.0 ms | 8.0 ms | +14.3 % | mineure |
| GET /api/recherche | latence | p95_ms | 9.0 ms | 42.0 ms | +366.7 % | **critique** |
| GET /api/statistiques | latence | p95_ms | 4.0 ms | 58.0 ms | +1350.0 % | **critique** |
| POST /api/emprunts | erreurs | taux_erreur_pct | 0.0 % | 8.9 % | +8.9 pts | **critique** |

*Explications*  
- **GET /api/livres** : probable cause – augmentation du temps de traitement moyen due à un changement de logique de pagination ou de sérialisation.  
- **GET /api/livres/{livre_id}** : probable cause – appel supplémentaire à la base de données pour récupérer des métadonnées.  
- **GET /api/membres/{membre_id}** : probable cause – nouvelle jointure avec la table des rôles alourdissant la requête.  
- **GET /api/recherche** : probable cause – refonte du moteur de recherche avec un algorithme plus lourd ou perte d’index, entraînant des scans complets.  
- **GET /api/statistiques** : probable cause – calculs statistiques exécutés en temps réel au lieu d’être pré‑agrégés, surcharge du serveur.  
- **POST /api/emprunts** : probable cause – nouvelle logique de validation qui renvoie systématiquement 503 en cas de surcharge du service d’inventaire.  

## Goulots d'étranglement  

- **GET /api/recherche** : part_temps_pct = 32.2 % en v2, p95 = 42 ms (vs 9 ms en v1).  
- **GET /api/statistiques** : part_temps_pct = 43.2 % en v2, p95 = 58 ms (vs 4 ms en v1).  

Ces deux endpoints consomment plus de 75 % du temps total et sont très lents.  

## Variations écartées (bruit)  
Aucune variation écartée n’a été identifiée.  

## Recommandations  

1. Analyser les requêtes SQL générées par **GET /api/recherche** et **GET /api/statistiques** pour identifier les scans ou jointures coûteuses.  
2. Vérifier la nouvelle logique de validation du **POST /api/emprunts** qui génère les 503 et corriger le traitement d’erreur.  
3. Ré‑exécuter le test de charge sur un environnement dédié afin d’écarter tout facteur externe de dégradation.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; la variabilité environnementale n’est pas prise en compte.  
- Les causes indiquées sont des hypothèses basées sur les changements de code connus, sans validation directe (ex. profils SQL).  
- Aucun test de charge supplémentaire n’a été réalisé pour confirmer la stabilité des métriques.
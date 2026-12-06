# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée en l’état : régressions majeures de latence et d’erreurs.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| requêtes          | 3107    | 2884    | -         |
| moyenne (ms)      | 17.1 ms | 30.5 ms | -         |
| p50 (ms)          | 10.0 ms | 12.0 ms | -         |
| p90 (ms)          | 35.0 ms | 67.0 ms | -         |
| p95 (ms)          | 64.0 ms | 105.3 ms| **+64.5 %** |
| p99 (ms)          | 101.9 ms| 225.0 ms| -         |
| max (ms)          | 152 ms  | 335 ms  | -         |
| temps cumulé (ms) | 53164 ms| 87428 ms| -         |
| débit (rps)       | 56.7 rps| 52.64 rps| **‑7.2 %** |
| taux d’erreur (%)| 0.0 %   | 1.01 %  | +1.01 pts |
| erreurs           | 0       | 29      | -         |

## Régressions détectées  

| endpoint      | type   | métrique      | v1   | v2   | variation | sévérité |
|---------------|--------|---------------|------|------|-----------|----------|
| GET /         | latence| p95_ms        | 67.8 ms | 122.0 ms | +79.9 % | majeure |
| GET /auth/login| latence| p95_ms        | 22.0 ms | 35.0 ms  | +59.1 % | majeure |
| GET /create   | erreurs| taux_erreur_pct| 0.0 % | 4.89 %   | +4.89 pts| majeure |
| POST /create  | latence| p95_ms        | 108.9 ms| 243.8 ms| +123.9 %| critique |

*Explications*  
- **GET /** : la réécriture de la lecture des articles augmente le temps de traitement de chaque requête (cause probable).  
- **GET /auth/login** : surcharge possible du serveur de développement lors du rendu du formulaire (cause probable).  
- **GET /create** : la nouvelle logique de notification des abonnés déclenche des exceptions serveur (cause probable).  
- **POST /create** : les écritures SQLite liées aux notifications sont beaucoup plus lourdes (cause probable).  

## Goulots d'étranglement  

- **GET /** : part du temps total **65.1 %**, p95 **122 ms** (+80 %), p99 **182 ms**.  
- **POST /create** : part du temps total **15.0 %**, p95 **243.8 ms** (+124 %), p99 **286.5 ms** (+104 %).  

## Variations écartées (bruit)  

- **GET /auth/register** : pas de régression significative, p95 diminue de 5.4 % et p‑value non significatif.  

## Recommandations  

1. Relancer le test dans un environnement isolé pour éliminer l’effet du serveur de développement partagé.  
2. Analyser et optimiser la nouvelle logique de lecture des articles ainsi que la notification des abonnés.  
3. Profiler les écritures SQLite lors du **POST /create** afin d’identifier les goulets d’écriture.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test, sans réplication.  
- L’environnement partagé a pu introduire du bruit non quantifié.  
- Les causes restent des hypothèses (« cause probable ») non confirmées par un profilage détaillé.
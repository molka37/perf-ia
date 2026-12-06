# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée ; des régressions de latence majeures sont détectées.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne_ms        | 2.2 ms  | 2.5 ms  | — |
| p50_ms            | 2.0 ms  | 2.0 ms  | — |
| p95_ms            | 4.0 ms  | 4.0 ms  | 0 % |
| débit_rps         | 65.45 rps | 63.77 rps | -2.6 % |
| taux_erreur_pct   | 0.0 %   | 0.42 %  | +0.42 pts |

## Régressions détectées  

| endpoint            | type   | métrique | v1 | v2 | variation | sévérité |
|---------------------|--------|----------|----|----|-----------|----------|
| GET / (accueil)     | latence| p50_ms   | 2.0 ms | 3.0 ms | +50 % | majeure |
| GET /auth/login     | latence| p95_ms   | 3.0 ms | 3.6 ms | +20 % | mineure |

- **GET /** : hausse du p50 de +50 % (Mann‑Whitney p‑value 7.56e‑07) → cause probable : contention accrue sur les ressources serveur (verrous, pool de connexions).  
- **GET /auth/login** : hausse du p95 de +20 % (Mann‑Whitney p‑value 0.00153) → cause probable : modification du processus d’authentification (appel supplémentaire à la base ou à un service externe).  

## Goulots d'étranglement  

- **GET /** (accueil) : consomme **57.1 %** du temps cumulé et montre une hausse significative du p50 (+50 %).  

## Variations écartées (bruit)  

- **GET /auth/register** : aucune hausse significative (p95 -5 %, p‑value > alpha_corrigé) ; les variations restent dans le bruit statistique.  

## Recommandations  

1. Relancer le test de charge dans un environnement contrôlé pour exclure une dégradation générale due à la charge du serveur.  
2. Analyser les logs et le profiling de l’endpoint **GET /** (accueil) pour identifier les éventuels goulots (verrous, I/O, requêtes DB).  
3. Examiner les changements récents du flux d’authentification afin de réduire le temps de réponse du login.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test ; la variabilité de l’infrastructure n’est pas prise en compte.  
- La confiance des tests de régression est de 0.9 (accueil) et 0.85 (login) ; des facteurs externes pourraient influencer les résultats.  
- Aucun endpoint ne montre de régression d’erreurs, mais le taux d’erreur global passe à 0.42 % (1 erreur) en v2, ce qui mérite une investigation supplémentaire.
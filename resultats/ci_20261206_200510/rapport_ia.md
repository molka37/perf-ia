# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée en l’état : régression critique détectée.**  

## Chiffres clés  

| métrique          | v1 | v2 | variation |
|-------------------|----|----|-----------|
| moyenne_ms        | 5.8 ms | 10.6 ms | +82.8 % |
| p95_ms            | 20.0 ms | 44.0 ms | **+120 %** |
| débit (rps)       | 64.0 rps | 61.5 rps | -3.9 % |
| taux d’erreur %   | 0.0 % | 0.0 % | 0.0 % |

*(les variations sont reprises telles qu’elles apparaissent dans le résumé ou l’analyse)*  

## Regessions détectées  

| endpoint            | type   | métrique | v1 | v2 | variation | sévérité |
|---------------------|--------|----------|----|----|-----------|----------|
| GET /users/{id}     | latence| p95_ms   | 5 ms | 45 ms | +800 % | critique |

**Explication** : le p95 passe de 5 ms à 45 ms (+40 ms) avec des tests statistiques très significatifs (Mann‑Whitney p‑value = 8.13e‑132, cliffs Δ = 1.0). Cause probable : modification du code v2 entraînant une requête SQL non indexée ou un appel externe plus lent.  

## Goulots d’étranglement  

- **GET /users/{id}** : part du temps total passe de 6.6 % à **47.8 %** ; p95 = 45 ms (800 % vs moyenne des autres endpoints <10 ms). Ce endpoint consomme la majorité du temps de réponse.  

## Variations écartées (bruit)  

- GET /categories : aucune hausse de latence > 5 ms, cliffs Δ = 0.206 < seuil.  
- GET /orders/{user_id} : +1 ms p95 (< ecart_min_latence_ms).  
- GET /products : pas de variation notable, cliffs Δ = 0.256.  
- GET /products/{id} : variation p99 négative (‑8.3 %).  
- GET /search : +1.4 ms p99 (< ecart_min_latence_ms), p‑value non significative.  
- POST /checkout : p‑value = 0.0721 > seuil, cliffs Δ = 0.059.  

## Recommandations  

1. Re‑exécuter le test de charge en isolant l’environnement pour confirmer que la dégradation du endpoint **GET /users/{id}** n’est pas due à une surcharge du serveur.  
2. Analyser les requêtes SQL ou les appels externes effectués par **GET /users/{id}** dans la version v2 : vérifier les index, les plans d’exécution et les temps de réponse des services dépendants.  

## Limites de cette analyse  

- Les conclusions reposent sur un seul jeu de mesures ; aucune réplication n’a été effectuée.  
- Le bruit statistique a été filtré selon des seuils pré‑définis, mais des effets subtils pourraient rester non détectés.  
- Les métriques d’erreur restent à 0 % ; d’éventuels problèmes de fiabilité ne sont pas couverts par ce test.
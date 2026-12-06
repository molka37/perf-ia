# Rapport de performance : v1 → v2  

## Verdict  
**❌ La version v2 ne peut pas être livrée ; des régressions critiques sont détectées.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|---|---|---|---|
| moyenne_ms | 7.1 ms | 20.4 ms | +190.1 % |
| p95_ms | 21.0 ms | 68.0 ms | **+223.8 %** |
| débit (rps) | 63.8 rps | 58.07 rps | -9.0 % |
| taux d’erreur % | 0.0 % | 0.22 % | +0.22 % |

*(les variations sont reprises telles qu’elles apparaissent dans le résumé ou l’analyse).*

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|---|---|---|---|---|---|---|
| GET /orders/{user_id} | latence | p95_ms | 9.0 ms | 83.0 ms | +822.2 % | critique |
| GET /products | latence | p99_ms | 10.0 ms | 346.9 ms | +3369.0 % | critique |
| GET /products/{id} | latence | p95_ms | 12.0 ms | 14.0 ms | +16.7 % | mineure |
| GET /users/{id} | latence | p95_ms | 7.0 ms | 49.0 ms | +600.0 % | critique |

**Explications**  
- **GET /orders/{user_id}** : p95 passe de 9 ms à 83 ms (+822 %). *Cause probable* : requête SQL ou appel de service devenu beaucoup plus coûteux (jointure manquante, index perdu).  
- **GET /products** : p99 passe de 10 ms à 346.9 ms (+3369 %). *Cause probable* : perte de cache ou appel externe très lent introduit dans v2, créant une queue de réponses très longues.  
- **GET /products/{id}** : p95 passe de 12 ms à 14 ms (+16.7 %). *Cause probable* : logique de récupération d’un produit individuel plus lourde (sérialisation JSON plus complexe).  
- **GET /users/{id}** : p95 passe de 7 ms à 49 ms (+600 %). *Cause probable* : appel à un service d’authentification ou de profil utilisateur devenu bloquant.  

## Goulots d'étranglement  

| endpoint | part du temps total % (v2) | p95_ms (v2) | p99_ms (v2) |
|---|---|---|---|
| GET /orders/{user_id} | 34.8 % | 83 ms (+822 %) | 90 ms |
| GET /users/{id} | 19.7 % | 49 ms (+600 %) | 55.9 ms |

Ces deux endpoints concentrent plus de **50 %** du temps cumulé en v2 et affichent les plus fortes latences.  

## Variations écartées (bruit)  

- **GET /categories** : aucune variation statistiquement significative (p‑value 0.128).  
- **GET /search** : variation de p95 (+12.5 %) non significative (p‑value 0.651) ; queue non significative.  
- **POST /checkout** : taux d’erreur passe de 0 % à 1.91 % mais Fisher p‑value = 0.0082 > 0.00143, donc pas de régression confirmée.  

## Recommandations  

1. Analyser les requêtes **GET /orders/{user_id}** et **GET /users/{id}** pour identifier les appels de services ou requêtes DB qui ont ralenti.  
2. Vérifier le cache et les dépendances externes utilisées par **GET /products**, notamment les appels qui pourraient créer la queue de réponses lentes.  
3. Mettre en place des tests de charge ciblés sur les endpoints critiques afin de valider les correctifs avant une nouvelle release.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; la variabilité environnementale n’est pas prise en compte.  
- Les causes restent des hypothèses (« cause probable ») non confirmées par du profiling code.  
- Le test ne couvre pas les scénarios de charge maximale ni les interactions multi‑services complexes.
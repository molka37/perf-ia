# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée en l’état : régressions critiques détectées.**  

## Chiffres clés  

| métrique            | v1      | v2      | variation |
|---------------------|---------|---------|-----------|
| moyenne_ms          | 8.8 ms  | 19.7 ms | +124 % |
| p95_ms              | 13.0 ms | 51.0 ms | +292.3 % |
| débit (rps)         | 60.63   | 57.07   | -5.9 % |
| taux_erreur_pct     | 0.0 %   | 1.09 %  | +1.09 pts |

## Régressions détectées  

| endpoint               | type    | métrique      | v1   | v2   | variation | sévérité |
|------------------------|---------|---------------|------|------|-----------|----------|
| GET /api/recherche     | latence | p95_ms        | 14.0 ms | 45.0 ms | +221.4 % | critique |
| GET /api/statistiques  | latence | p95_ms        | 8.0 ms  | 60.0 ms | +650.0 % | critique |
| POST /api/emprunts     | erreurs | taux_erreur_pct| 0.0 %  | 6.59 % | +6.59 pts| critique |

*Explications*  
- **GET /api/recherche** : la p95 passe de 14 ms à 45 ms (+221 %). Cause probable : refonte du module de recherche avec requêtes plus lourdes ou perte du cache.  
- **GET /api/statistiques** : la p95 passe de 8 ms à 60 ms (+650 %). Cause probable : nettoyage du code qui a désactivé ou contourné le cache, augmentant le temps de calcul.  
- **POST /api/emprunts** : le taux d’erreur monte de 0 % à 6.59 % (+6.59 pts). Cause probable : nouvelle gestion des emprunts concurrents introduisant un verrou en base, générant des 503 sous charge.  

## Goulots d'étranglement  

- **GET /api/recherche** – part du temps total : **28.9 %** en v2, p95 = 45 ms (critique).  
- **GET /api/statistiques** – part du temps total : **39.0 %** en v2, p95 = 60 ms (critique).  
- **POST /api/emprunts** – part du temps total : **9.4 %** en v2, taux d’erreur = 6.59 % (critique).  

## Variations écartées (bruit)  

- **GET /api/livres** : variations faibles (p95 +7.7 %) avec p‑value = 0.154 > 0.00167 et cliffs_delta = 0.035 < 0.33.  
- **GET /api/livres/{livre_id}** : augmentation de p95 de +9.1 % (1 ms < ecart_min_latence_ms) et p‑value = 0.292 > 0.00167.  
- **GET /api/membres/{membre_id}** : pas de dégradation (p99 -16.7 %).  

## Recommandations  

1. Relancer le test de charge dans un environnement isolé pour exclure tout impact environnemental.  
2. Analyser la nouvelle implémentation du moteur de recherche et réactiver le cache si possible.  
3. Vérifier le mécanisme de mise en cache de l’endpoint **/api/statistiques** après le nettoyage du code.  
4. Examiner la gestion des verrous dans **POST /api/emprunts** afin de réduire les 503 sous forte charge.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test ; la variabilité intra‑run n’est pas prise en compte.  
- Les causes identifiées restent des hypothèses (« cause probable ») non confirmées par instrumentation.  
- Le test a été réalisé sur un environnement qui pourrait différer de la production (ex. ressources partagées).
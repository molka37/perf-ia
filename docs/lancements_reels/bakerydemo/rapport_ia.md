# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée ; des régressions majeures sont détectées.**  

## Chiffres clés  

| métrique            | v1      | v2      | variation |
|---------------------|---------|---------|-----------|
| requêtes            | 1142    | 1113    | -2.5 % (calculé à partir du débit) |
| moyenne (ms)        | 51.9 ms | 62.9 ms | +21.2 % |
| p50 (ms)            | 44.0 ms | 50.0 ms | +13.6 % |
| p90 (ms)            | 89.0 ms | 112.0 ms| +25.8 % |
| p95 (ms)            | 108.0 ms| 139.0 ms| **+28.7 %** |
| p99 (ms)            | 155.8 ms| 186.8 ms| +19.9 % |
| max (ms)            | 278 ms  | 310 ms  | +11.5 % |
| débit (rps)         | 10.02   | 9.79    | **-2.3 %** |
| taux d’erreur (%)   | 0.0 %   | 2.96 %  | **+2.96 pts** |
| erreurs             | 0       | 33      | +33 |

## Régressions détectées  

| endpoint                     | type    | métrique   | v1   | v2   | variation | sévérité |
|------------------------------|---------|------------|------|------|-----------|----------|
| GET /blog/                   | latence | p95_ms     | 123.5 ms | 161.0 ms | **+30.4 %** | majeure |
| GET /breads/{pain}/          | latence | p95_ms     | 74.4 ms  | 143.5 ms | **+92.9 %** | majeure |
| GET /locations/{boulangerie}/| erreurs | taux_erreur_pct | 0.0 % | 31.13 % | **+31.13 %** | critique |

*Explications*  
- **GET /blog/** : cause probable – modification du template du blog qui ajoute du HTML/CSS supplémentaire, augmentant le temps de rendu côté serveur.  
- **GET /breads/{pain}/** : cause probable – ajout de la logique d’affichage des pains similaires, entraînant des requêtes supplémentaires ou des jointures plus lourdes.  
- **GET /locations/{boulangerie}/** : cause probable – nouvelle logique d’affichage du numéro de rue qui déclenche des exceptions (valeur manquante) dans la vue, générant des erreurs 500.  

## Goulots d'étranglement  

- **GET /blog/** : part_temps_pct = 17.2 % ; p95 = 161 ms (+30 % vs v1) – consomme une part importante du temps total.  
- **GET /search/?q=** : part_temps_pct = 19.7 % ; p95 = 146.2 ms (+24 % vs v1) – forte contribution au temps global.  

## Variations écartées (bruit)  

- GET / (accueil) – p‑value 0.243 > 0.001, aucune hausse significative du p95.  
- GET /api/v2/images/ – p‑value 0.00389 > 0.001, hausse non significative.  
- GET /api/v2/pages/ (blog) – p‑value 0.246 > 0.001.  
- GET /blog/{article}/ – p‑value 0.535 > 0.001, légère baisse de latence.  
- GET /breads/ – p‑value 0.117 > 0.001.  
- GET /locations/ – p‑value 0.094 > 0.001.  
- GET /search/?q= – p‑value 0.00163 > 0.001, variation de latence insuffisante.  

## Recommandations  

1. Relancer le test de charge sur une machine dédiée pour exclure un impact environnemental.  
2. Analyser le nouveau template du blog et la logique d’affichage des pains similaires afin d’identifier et d’éliminer les goulets de performance.  
3. Inspecter le code de la vue `/locations/{boulangerie}/` pour corriger les exceptions qui génèrent les erreurs 500.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de charge ; la variabilité environnementale n’est pas entièrement contrôlée.  
- Les causes identifiées sont des hypothèses basées sur les changements de code, sans profilage détaillé.  
- Les variations non significatives sont exclues, mais pourraient devenir pertinentes avec un volume de trafic plus élevé.
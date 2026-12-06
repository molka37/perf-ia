# Rapport de performance : v1 → v2  

## Verdict  
**La version v2 ne peut pas être livrée ; des régressions majeures sont constatées.**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|----------|----|----|-----------|
| p95 (ms) | 698.5 ms | 949.8 ms | +36.0 % |
| débit (rps) | 7.44 rps | 6.27 rps | -15.7 % |
| taux d’erreur (%) | 0.0 % | 1.4 % | +1.4 pts |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| GET /api/v2/pages/ (blog) | latence | p95 ms | 653.1 ms | 923.5 ms | +41.4 % | majeure |
| GET /blog/ | latence | p95 ms | 768.8 ms | 1063.0 ms | +38.3 % | majeure |
| GET /breads/{pain}/ | latence | p95 ms | 477.6 ms | 923.3 ms | +93.3 % | majeure |
| GET /locations/{boulangerie}/ | erreurs | taux_erreur % | 0.0 % | 24.39 % | +24.39 % | critique |
| GET /locations/ | latence | p95 ms | 514.9 ms | 692.2 ms | +34.4 % | majeure |

*Explications*  
- **GET /api/v2/pages/ (blog)** : cause probable – complexité accrue du rendu du blog suite à la simplification du gabarit.  
- **GET /blog/** : cause probable – ajout du calcul des suggestions de recherche et du nouveau template de liste du blog.  
- **GET /breads/{pain}/** : cause probable – affichage des pains similaires entraînant des requêtes supplémentaires.  
- **GET /locations/{boulangerie}/** : cause probable – nouvelle logique d’affichage du numéro de rue provoquant des exceptions serveur (500).  
- **GET /locations/** : cause probable – enrichissement de la page de localisation avec le numéro de rue.  

## Goulots d'étranglement  

- **GET /blog/** : part du temps total **19.1 %**, p95 = 1063 ms (+38 %).  
- **GET /breads/{pain}/** : part du temps total **20.4 %**, p95 = 923 ms (+93 %).  
- **GET /api/v2/pages/ (blog)** : part du temps total **11.7 %**, p95 = 923 ms.  

## Variations écartées (bruit)  

- GET /, GET /api/v2/images/, GET /blog/{article}/, GET /breads/, GET /search/?q= (non significatives ou déjà répertoriées).  

## Recommandations  

1. Analyser les templates modifiés (blog list, pain detail, localisation) pour identifier boucles ou requêtes supplémentaires.  
2. Vérifier les logs serveur pour les 500 errors sur **/locations/{boulangerie}/** afin de corriger les exceptions liées au numéro de rue.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; aucune réplication n’a été effectuée.  
- Les variations d’erreur sont basées sur un petit nombre d’échecs (10 / 713 requêtes).  
- Les causes restent des hypothèses (« cause probable ») et nécessitent une investigation approfondie.
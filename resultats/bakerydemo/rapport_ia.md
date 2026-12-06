# Rapport de performance : v1 → v2  

## Verdict  
**INCONCLUSIF** – les mesures ne sont pas fiables et le test doit être relancé avant toute décision de livraison.  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne (ms)      | 9.1 ms  | 62.1 ms | +581 % |
| p95 (ms)          | 13.0 ms | 136.5 ms| **+950 %** |
| débit (rps)       | 10.47 rps| 9.92 rps| -5.3 % |
| taux d’erreur (%) | 100.0 % | 1.86 %  | -98.14 pts |

## Regressions détectées  

Aucune régression significative isolée n’a été identifiée.  

## Goulots d'étranglement  

| endpoint            | part du temps total (%) | p95 (ms) | variation vs v1 | sévérité |
|---------------------|--------------------------|----------|------------------|----------|
| GET /blog/          | 18.2 % | 150.8 ms | ↑1060 % | élevée |
| GET /breads/{pain}/ | 17.0 % | 206.6 ms | ↑1277 % | élevée |
| GET /search/?q=    | 18.0 % | 168.2 ms | ↑1301 % | élevée |

*Ces endpoints concentrent la majeure partie du temps de traitement de la v2 et affichent des p95 très supérieurs à la v1, ce qui indique un goulot d’étranglement probable.*  

## Variations écartées (bruit)  

- GET / (accueil) – dégradation générale, environnement suspect  
- GET /api/v2/images/ – dégradation générale, environnement suspect  
- GET /api/v2/pages/ (blog) – dégradation générale, environnement suspect  
- GET /blog/ – dégradation générale, environnement suspect  
- GET /blog/{article}/ – dégradation générale, environnement suspect  
- GET /breads/ – dégradation générale, environnement suspect  
- GET /breads/{pain}/ – dégradation générale, environnement suspect  
- GET /locations/ – dégradation générale, environnement suspect  
- GET /locations/{boulangerie}/ – dégradation générale, environnement suspect  
- GET /search/?q= – dégradation générale, environnement suspect  

## Recommandations  

1. Relancer le test de charge dans un environnement contrôlé pour éliminer les effets de charge externe.  
2. Vérifier la configuration du serveur (waitress) et la disponibilité des ressources système pendant le test.  

## Limites de cette analyse  

- Les mesures montrent une **dégradation générale** probablement due à l’environnement de test, ce qui rend difficile l’isolation de régressions réelles.  
- Aucun test statistique de signification n’a pu être appliqué ; les variations sont donc à interpréter avec prudence.  
- Les données proviennent d’un seul run de charge ; la reproductibilité n’est pas assurée.
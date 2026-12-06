# Rapport de performance : v1 → v2  

## Verdict  
**❌ La version v2 ne peut pas être livrée en l’état (régression détectée).**  

## Chiffres clés  

| métrique | v1 | v2 | variation |
|---|---|---|---|
| moyenne_ms | 2.2 ms | 2.4 ms | – |
| p95_ms | 4.0 ms | 4.0 ms | 0 % |
| débit (rps) | 65.45 rps | 65.66 rps | 0.3 % |
| taux_erreur_% | 0.0 % | 0.0 % | 0 % |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|---|---|---|---|---|---|---|
| GET / (accueil) | latence | p95_ms | 4 ms | 5 ms | 25 % | majeure |
| GET /auth/login | latence | p95_ms | 3 ms | 4 ms | 33.3 % | majeure |

*GET / (accueil) :* p95 passe de 4 ms à 5 ms (+25 %), Mann‑Whitney p‑value = 2.39e‑08 < 0.00333 (significatif).  
*GET /auth/login :* p95 passe de 3 ms à 4 ms (+33,3 %), Mann‑Whitney p‑value = 1.27e‑05 < 0.00333 (significatif).  

## Goulots d'étranglement  

- **GET / (accueil)** – consomme **56.9 %** du temps cumulé, p95 le plus élevé (5 ms).  

## Variations écartées (bruit)  

- **GET /auth/register** – aucune hausse significative du p95, aucune augmentation d’erreurs ; variations jugées comme bruit.  

## Recommandations  

1. Analyser le code de la page d’accueil et du login pour identifier les ajouts récents (ex. middleware, logs, appels DB).  
2. Relancer le test dans un environnement contrôlé afin d’exclure une éventuelle dégradation globale du système.  

## Limites de cette analyse  

- Les mesures proviennent d’un seul run de test de charge ; aucune réplication n’a été effectuée.  
- Les variations globales (p95, débit) sont nulles ou très faibles, mais les régressions locales restent majeures.  
- Les causes restent des hypothèses (« cause probable ») et n’ont pas été confirmées par un audit de code.
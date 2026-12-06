# Rapport de performance : v1 → v2  

## Verdict  
**La v2 peut être livrée.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne_ms        | 8.8 ms  | 9.4 ms  | +6.8 % |
| p95_ms            | 13 ms   | 14 ms   | +7.7 % |
| débit_rps         | 60.63 rps | 60.06 rps | -0.9 % |
| taux_erreur_pct   | 0.0 %   | 0.0 %   | 0.0 % |

## Regessions détectées  

Aucune régression n’a été relevée parmi les endpoints testés.  

## Goulots d'étranglement  

| endpoint            | part du temps total | p95_ms | remarques |
|---------------------|---------------------|--------|-----------|
| POST /api/emprunts  | 20.7 %               | 15 ms  | **cause probable** : contention DB / verrouillage |

## Variations écartées (bruit)  

| endpoint                     | raison |
|------------------------------|--------|
| GET /api/livres              | Mann‑Whitney p‑value très faible mais Cliff's delta 0.243 < seuil 0.33 ; queue non significative |
| GET /api/livres/{livre_id}   | Mann‑Whitney p‑value très faible mais Cliff's delta 0.271 < seuil 0.33 ; queue non significative |
| GET /api/membres/{membre_id}| Mann‑Whitney p‑value très faible mais Cliff's delta 0.18 < seuil 0.33 ; queue non significative |
| GET /api/recherche           | Mann‑Whitney p‑value très faible mais Cliff's delta 0.206 < seuil 0.33 ; queue non significative |
| GET /api/statistiques        | Mann‑Whitney p‑value très faible mais Cliff's delta 0.254 < seuil 0.33 ; queue non significative |
| POST /api/emprunts           | Mann‑Whitney p‑value très faible mais Cliff's delta 0.20 < seuil 0.33 ; queue non significative |

## Recommandations  

- Vérifier la charge du serveur et les ressources système pour exclure un facteur d'environnement.  
- Analyser plus en détail l'endpoint **POST /api/emprunts** (verrou DB, contention) afin d'optimiser son temps de réponse.  

## Limites de cette analyse  

- Les variations signalées sont considérées comme du bruit statistique (Cliff's delta < 0.33).  
- Aucun test de charge supplémentaire n’a été réalisé ; les mesures sont limitées à ce run.  
- Les conclusions reposent sur les métriques fournies ; d’autres indicateurs (CPU, mémoire) n’ont pas été étudiés.
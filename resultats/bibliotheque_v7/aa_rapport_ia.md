# Rapport de performance : v1 → v2  

## Verdict  
**INCONCLUSIF – les mesures ne sont pas fiables, le test doit être relancé avant toute décision de livraison.**  

## Chiffres clés  

| métrique          | v1      | v2      | variation |
|-------------------|---------|---------|-----------|
| moyenne (ms)      | 5.8 ms  | 6.0 ms  | +3.4 % |
| p95 (ms)          | 9.0 ms  | 10.0 ms | +11.1 % |
| débit (rps)       | 64.04 rps | 64.22 rps | +0.3 % |
| taux d’erreur (%) | 0.0 %   | 0.0 %   | 0.0 % |

## Régressions détectées  

| endpoint | type | métrique | v1 | v2 | variation | sévérité |
|----------|------|----------|----|----|-----------|----------|
| *Aucune régression isolée détectée* | – | – | – | – | – | – |

*Explication* : aucune des variations dépasse le seuil de signification ; les hausses observées sont homogènes et attribuées à l’environnement de test.  

## Goulots d'étranglement  

- **POST /api/emprunts** – part du temps total : **24.6 %** (endpoint le plus fréquent et le plus lent).  
- **GET /api/livres** – part du temps total : **18.7 %** (deuxième contributeur majeur de latence).  

## Variations écartées (bruit)  

- GET /api/livres : hausse de latence ~11 % (p95) – dégradation générale, environnement suspect.  
- GET /api/livres/{livre_id} : hausse de latence ~14 % (p95) – même remarque.  
- GET /api/membres/{membre_id} : hausse de latence ~13 % (p95) – même remarque.  
- GET /api/recherche : hausse de latence ~11 % (p95) – même remarque.  
- GET /api/statistiques : augmentation du p99 (+40 %) – non significative (p‑value > seuil).  
- POST /api/emprunts : hausse de latence ~16 % (p99) – même remarque.  

## Recommandations  

1. Relancer le test de charge dans un environnement contrôlé pour éliminer les effets externes.  
2. Vérifier la charge du serveur et les processus en arrière‑plan pendant l’exécution du test.  

## Limites de cette analyse  

- Analyse basée sur un seul run de test, potentiellement influencé par des facteurs externes (conteneurs, réseau, charge du serveur).  
- Absence de mesures de ressources (CPU, mémoire) qui pourraient expliquer les hausses de latence.  
- Les variations ne sont pas décomposées par sous‑composants (DB, cache, etc.).
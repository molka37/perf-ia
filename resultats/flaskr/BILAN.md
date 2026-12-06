# Bilan : test réel de perf-ia sur Flaskr (6 décembre 2026)

## Ce qui a été testé

- **Application** : Flaskr, le blog du tutoriel officiel de Flask (Flask + SQLite, pages HTML).
  `projets-test/flaskr/v1` = code original ; `v2` = 3 régressions injectées dans `flaskr/blog.py`.
- **Charge** : JMeter 5.6.3, 10 utilisateurs, 60 s par version. Chaque utilisateur crée son compte,
  se connecte, puis enchaîne au hasard `GET /`, `GET /auth/login`, `GET /auth/register`,
  `GET /create` et, plus rarement, `POST /create`. La base contient 200 articles au départ.
- **Mesures** : v1 (3 240 requêtes), v1 bis pour le test A/A (3 242), v2 (3 024).
- **IA** : Groq, `openai/gpt-oss-120b`.

| Régression injectée (v2) | Endpoint | Mesuré |
|---|---|---|
| F1 : requêtes N+1 (une requête SQL par article) | `GET /` | médiane 19 → 40 ms, p95 68 → 122 ms |
| F2 : notification synchrone (+150 ms) | `POST /create` | médiane 69 → 222 ms |
| F3 : brouillon qui plante (~5 %) | `GET /create` | 0 → 4,9 % d'erreurs HTTP 500 |

## Résultats

| | 1er lancement | Après corrections |
|---|---|---|
| Régressions trouvées par l'IA (rappel) | 3 / 3 (100 %) | 3 / 3 (100 %) |
| Fausses alertes v1 → v2 | 1 (`GET /auth/login`) | 1 (même endpoint, voir plus bas) |
| **Test A/A : fausses alertes de l'IA** | **1 (précision 0 %)** | **0 (précision 100 %)** |
| Sévérités correctes | 33 % | 100 % |
| Chiffres inventés dans le rapport | 0 | 0 |
| Goulots trouvés | 2 / 3 (`GET /create` oublié) | 2 / 3 |

Contrôle sur ShopAPI après la modification du prompt : résultats identiques à avant (rappel de
l'IA de 80 %, test A/A parfait). La correction ne dégrade pas les autres applications.

## Problèmes trouvés et corrections

1. **L'IA signalait une régression dans le test A/A** : `GET /auth/login`, p90 de 13 à 15 ms.
   La cause est double. Le prompt disait qu'« un écart petit en ms mais très significatif est une
   vraie régression », sans aucun minimum en millisecondes. L'IA a aussi inventé une cause à partir
   des « changements annoncés » du contexte, alors que les deux versions étaient identiques.
   **Correction** : le résumé statistique transmet `ecart_min_latence_ms` (5 ms, le même seuil que
   la règle sans IA) et le prompt l'impose. Le prompt précise aussi que le contexte dit seulement
   où chercher une cause, et ne prouve jamais une régression.
2. **Les sévérités attendues étaient fausses** (erreur dans la vérité terrain, pas de l'IA). Selon
   l'échelle du prompt, +80 % sur le p95 et +4,9 points d'erreurs donnent « majeure ».
3. **Message d'assertion trompeur** : « session perdue » s'affichait pour une erreur 500.
   **Correction** : le message indique maintenant les deux cas possibles.

## Ce qui reste (limites assumées)

- **`GET /auth/login` en v2** (p95 de 22 à 35 ms, médiane stable) est signalé à la fois par la règle
  et par l'IA. Ce n'est pas du hasard : il ne bouge pas dans le test A/A. C'est un **effet
  collatéral** de F1 : le serveur de développement Flask est partagé, et les pages d'accueil devenues
  plus lourdes ralentissent la queue des autres requêtes. L'IA l'explique d'ailleurs par une
  « surcharge du serveur ». La vérité terrain le compte comme une fausse alerte, car le code de
  cet endpoint n'a pas changé.
- **Causes** : l'IA attribue l'erreur de `GET /create` à la notification au lieu du brouillon. Sans
  accès au code, les causes restent des hypothèses à faire **valider par les étudiants** (tableau
  de bord).
- **Goulot `GET /create`** (qui échoue souvent) non cité par l'IA : effet de bord déjà connu
  (voir `outil/prompts/journal_prompts.md`).
- **Bruit** : une seule exécution par version, serveur de développement et JMeter sur la même machine.

## Fichiers

- Rapport de l'IA : `rapport_ia.md` ; analyse JSON : `ai_analysis.json` ; évaluation : `evaluation.json`
- Test A/A : `aa_rapport_ia.md`, `aa_evaluation.json`
- Rapports HTML de JMeter : `rapport_jmeter_v1/index.html`, `rapport_jmeter_v2/index.html`
- Tableau de bord : `streamlit run outil/dashboard/app.py -- --results resultats/flaskr`

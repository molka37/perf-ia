# Validation de l'analyse et de la détection de régressions : lancements réels

Date : 6 décembre 2026. Branche : `flaskr-test-reel`.

Ce document rassemble les résultats des **lancements réels** de perf-ia après les améliorations de
l'analyse (commits `6602ab4` et précédents) : de nouvelles mesures JMeter, puis l'analyse
statistique, l'IA et l'évaluation par la vérité terrain. Les fichiers produits sont dans
[`lancements_reels/`](lancements_reels/) (résumés, détections, analyses de l'IA, rapports,
évaluations). Les `.jtl` bruts ne sont pas conservés (trop volumineux).

Le système sous test (`projets-test/`) et ses rapports (`resultats/`) n'ont **pas été modifiés** :
les mesures ont été écrites ailleurs, puis seules les sorties de l'analyse ont été copiées ici.

## 1. Ce qui a été amélioré dans l'analyse (`outil/`)

| Amélioration | Fichier | Pourquoi |
|---|---|---|
| Écart minimal de latence (5 ms) transmis à l'IA | `analysis/analyze.py`, `prompts/analyste.md` | l'IA et la règle jugent avec le même seuil |
| Le contexte sert seulement à proposer une cause | `prompts/analyste.md` | l'IA inventait des causes à partir des « changements annoncés », même en A/A |
| **Taille d'effet** : Mann-Whitney retenu seulement si delta de Cliff >= 0,33 | `analysis/analyze.py`, prompt | avec des centaines de requêtes, Mann-Whitney est « significatif » pour du simple bruit de machine |
| Régression de la **médiane** (p50 +10 % et +5 ms, avec effet suffisant) | `analysis/analyze.py` | couvre les ralentissements où le p95 bouge peu ; le garde-fou les rattrape si l'IA les oublie |
| **Échantillon insuffisant** (< 30 requêtes) : pas de conclusion sur la latence ni sur un goulot | `analysis/analyze.py`, prompt | les percentiles sur 10 requêtes ne veulent rien dire |
| **Endpoints non comparés** (présents dans une seule version) signalés | `analysis/analyze.py`, prompt | ils étaient ignorés sans le dire |
| `.jtl` écrit au fur et à mesure, `.jtl` vide refusé | `jmeter/jmeter.py` | un test interrompu laissait un `.jtl` vide, puis l'analyse tournait sur rien |

Tout est général : aucune de ces modifications ne dépend d'une application testée. Le détail et
l'historique sont dans `outil/prompts/journal_prompts.md` (entrées 11 et 12).

### Pourquoi la taille d'effet (0,33)

Delta de Cliff (de 0 à 1) observé sur toutes les mesures disponibles :

| Situation | Mann-Whitney | Delta de Cliff |
|---|---|---|
| Vraies régressions (toutes applications) | p < 1e-16 | **0,51 à 1,0** |
| Bruit, tests A/A (deux versions identiques) | souvent p < 0,002, donc « significatif » | **0,09 à 0,27** |

Exemple marquant (A/A Bibliothèque, lancement réel) : les 6 endpoints ont une p-value entre 1e-07
et 1e-16 alors que les deux versions sont identiques. Le delta (0,18 à 0,27) évite 6 fausses alertes.

## 2. Protocole des lancements réels

- **Mesure** : Apache JMeter 5.6.3. Pour chaque application : v1, puis **v1 bis** (test A/A : la
  même version mesurée deux fois, pour estimer le bruit), puis v2.
- **IA** : Groq, modèle `openai/gpt-oss-120b`.
- **Évaluation** : comparaison avec `ground_truth.json` (régressions injectées, jamais montrées à
  l'IA). « Règle » = détecteur statistique sans IA ; « IA » = analyse du LLM après garde-fou.

| Application | Description | Versions | Durée, utilisateurs | Requêtes v1 / v2 |
|---|---|---|---|---|
| ShopAPI | API e-commerce (FastAPI, SQLite) | dossiers `v1/`, `v2/` | 60 s, 10 | 3 484 / 3 099 |
| Bibliothèque | API de bibliothèque (FastAPI, SQLite) | dossiers `v1/`, `v2/` | 60 s, 10 | 3 498 / 3 289 |
| Bakerydemo | **vraie application** Wagtail/Django (GitHub) | commits `perf-v1`, `perf-v2` | 120 s, 8 | 1 173 / 1 148 |

## 3. Résultats

### Synthèse

| Application | Régressions trouvées (IA) | Fausses alertes v1 → v2 | Test A/A | Sévérités correctes | Chiffres inventés |
|---|---|---|---|---|---|
| ShopAPI | 4 / 5 | 0 | OK | 2 / 4 | 0 |
| Bibliothèque | 3 / 3 | 0 | OK | 3 / 3 | 0 |
| Bakerydemo | 3 / 4 | 0 | OK | 3 / 3 | 0 |
| **Total** | **10 / 12 (83 %)** | **0** | **3 / 3** | 8 / 10 | **0** |

La règle sans IA obtient exactement les mêmes détections que l'IA sur les trois applications.

### ShopAPI

| Régression | Endpoint | Mesuré (v1 → v2) | Détectée |
|---|---|---|---|
| R1 : requêtes N+1 | `GET /orders/{user_id}` | p95 19 → 108 ms, delta 1,0 | oui (critique) |
| R2 : cache supprimé | `GET /products/{id}` | p95 16,6 → 24 ms, delta 0,72 | oui (majeure) |
| R3 : timeout de paiement trop court | `POST /checkout` | 0 → 9 erreurs (2,6 %), Fisher p = 0,0026 | **non** |
| R4 : recalcul sur ~3 % des requêtes | `GET /products` | requêtes lentes 3 → 30, test de queue p = 1e-07 | oui (critique) |
| R5 : journal d'audit synchrone | `GET /users/{id}` | p95 13 → 52 ms, delta 1,0 | oui (critique) |

- **R3 manquée** : p = 0,0026, juste au-dessus du seuil corrigé de Bonferroni (0,0014). C'est le
  prix de « zéro fausse alerte ».
- **Sévérités à 2 / 4** : l'IA applique l'échelle du prompt (+300 % sur le p95 donne « critique »),
  alors que les sévérités attendues de ShopAPI avaient été fixées avant les mesures. L'IA n'est pas
  en faute.
- **A/A** : OK, 0 fausse alerte.

### Bibliothèque

| Régression | Endpoint | Mesuré (v1 → v2) | Détectée |
|---|---|---|---|
| B1 : parcours complet du catalogue | `GET /api/recherche` | p95 14 → 45 ms, delta 0,99 | oui (critique) |
| B2 : cache des statistiques supprimé | `GET /api/statistiques` | p95 8 → 60 ms, delta 1,0 | oui (critique) |
| B3 : verrou trop court | `POST /api/emprunts` | 0 → 6,6 % d'erreurs | oui (critique) |

- Sévérités 3 / 3 ; causes proches de la réalité, car le fichier `contexte.md` aide l'IA.
- **A/A** : OK, 0 fausse alerte, grâce à la taille d'effet (voir section 1). L'IA cite à tort un
  goulot (`POST /api/emprunts`) alors qu'aucun endpoint ne se détache (effet de bord déjà connu).

### Bakerydemo (vraie application)

| Régression | Endpoint | Mesuré (v1 → v2) | Détectée |
|---|---|---|---|
| K1 : cache de gabarit supprimé | `GET /blog/` | p95 124 → 161 ms, delta 0,51 | oui (majeure) |
| K2 : « pains similaires » en N+1 | `GET /breads/{pain}/` | p95 74 → 144 ms, delta 0,61 | oui (majeure) |
| K3 : `int()` sur l'adresse | `GET /locations/{boulangerie}/` | 0 → **31 % d'erreurs** | oui (critique) |
| K4 : suggestions recalculées | `GET /search/?q=` | p99 201 → 212 ms, test de queue p = 0,7 | **non** |

- **K4 manquée** : la régression s'est à peine produite pendant la mesure (le maximum ne passe que
  de 216 à 310 ms). Ni la règle ni l'IA ne pouvaient la voir : c'est une limite de la mesure, pas
  de l'analyse.
- Les témoins varient fortement sur cette vraie application (par exemple l'accueil, p95 131 →
  174 ms), mais leur delta reste < 0,25 : **aucune fausse alerte**.
- **A/A** : OK, 0 fausse alerte.
- Les anciens résultats `resultats/bakerydemo` (0 régression sur 4) venaient d'une mesure
  défectueuse : la v2 mesurée ne contenait pas les régressions.

## 4. Verdict

**L'analyse et la détection de régressions sont acceptables pour le projet :**
- 10 régressions sur 12 détectées, **aucune fausse alerte** (ni en v1 → v2 ni en A/A), sur trois
  applications dont une vraie application open source ;
- **aucun chiffre inventé** dans les rapports de l'IA ;
- les deux régressions manquées s'expliquent : un choix statistique assumé (R3) et une régression
  absente de la mesure (K4).

## 5. Limites

1. **Une seule exécution par version** : la stabilité des résultats (et de l'IA, qui ne répond pas
   toujours de la même façon) n'est pas mesurée sur plusieurs lancements.
2. **Marge du seuil de bruit** : le bruit monte jusqu'à un delta de 0,27 (seuil 0,33). Les vraies
   régressions restent très au-dessus (0,51 et plus), mais une machine plus chargée pourrait s'en
   approcher.
3. **Bonferroni est conservateur** : de petites hausses d'erreurs (R3) peuvent être manquées.
4. **Causes** : l'IA n'a pas accès au code. Ses causes sont des hypothèses, justes quand le
   contexte l'aide (Bibliothèque), vagues sans contexte (ShopAPI), parfois fausses (K1 :
   « HTML/CSS supplémentaire » au lieu d'un cache supprimé). La validation par les étudiants reste
   nécessaire.
5. **Goulots** : l'IA en cite parfois un sans raison (A/A Bibliothèque) ou en oublie un qui échoue
   souvent.
6. **Environnement** : serveur et JMeter sur la même machine (un seul PC Windows).

## 6. Fichiers

```
docs/lancements_reels/<application>/
  summary.json, aa_summary.json        résumé statistique (entrée de l'IA)
  baseline.json, aa_baseline.json      détection par la règle sans IA
  ai_analysis.json, aa_ai_analysis.json  analyse de l'IA (après garde-fou)
  rapport_ia.md, aa_rapport_ia.md      rapport rédigé par l'IA
  evaluation.json, aa_evaluation.json  évaluation par la vérité terrain
  versions.json                        versions comparées (Bakerydemo, ShopAPI, Bibliothèque)
```

Les chemins `fichier_v1` et `fichier_v2` dans les `summary.json` désignent les `.jtl` d'origine,
écrits dans un dossier temporaire qui n'existe plus.

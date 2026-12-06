# Journal de prompts : sujet 11

> **Fichiers actuels** : `analyste.md` et `redacteur.md` contiennent la **version finale** du prompt
> (la dernière étape de ce journal). Les versions intermédiaires (v1 à v6) ont été retirées du projet
> pour le garder simple ; ce journal décrit chacune d'elles, et elles restent consultables dans
> l'historique Git.


Analyse des résultats de performance et détection de régressions par IA.

## Conditions communes à toutes les expériences

| Paramètre | Valeur |
|---|---|
| Modèle | `openai/gpt-oss-120b` via Groq (offre gratuite, 8 000 tokens/min) |
| Température | 0 |
| Architecture | 2 rôles : **analyste** (JSON validé, jusqu'à 2 corrections) puis **rédacteur** (rapport Markdown) |
| Entrée de l'IA | résumé statistique calculé par pandas (`summary.json`) : jamais le JTL brut, jamais la vérité terrain |
| Machine | PC Windows ; application testée et générateur de charge sur la même machine |
| Évaluation | `evaluation/evaluate.py` : précision, rappel, fausses alertes, chiffres inventés, sévérité, coût ; causes validées à la main |
| Référence sans IA | règle statistique fixe (`analysis/analyze.py`) |

Méthode : **une seule variable change à la fois** (le texte du prompt) ; les mesures (fichiers JTL)
sont identiques pour toutes les versions comparées dans une même série.

Séries de mesures :
- **Série A** : ShopAPI, 30 utilisateurs, régressions R1 à R4 (PC saturé : temps dominés par l'attente).
- **Série B** : ShopAPI, 10 utilisateurs, R1 à R5 (R5 ajoutée **après** l'écriture du prompt v2).
- **Série C** : nouvelle mesure de ShopAPI (10 utilisateurs, R1 à R5) + application **Bibliothèque**
  (3 régressions B1 à B3), qui n'a **jamais** servi à écrire les prompts.

---

## Entrée 1 : prompts v1 (version initiale)

**Fichiers** : `analyste_v1.md`, `redacteur_v1.md`

**Choix de conception**
- Rôle d'expert (« ingénieur performance senior »).
- Chiffres fournis déjà calculés ; interdiction d'en inventer ; valeurs à recopier exactement.
- Sortie JSON imposée, valeurs fermées (`type`, `metrique`, `severite`).
- Seuils de sévérité explicites (critique ≥ +100 %, majeure +25 à +100 %, mineure +10 à +25 %).
- Règle anti-bruit : « une p-value Mann-Whitney ≥ 0,01 n'est pas une régression ».
- Consigne : « regarder le p99, une régression peut ne toucher que la queue ».

**Résultats**

| Série | Trouvées | Ratée | Fausses alertes | Chiffres inventés |
|---|---|---|---|---|
| A | 2/4 (rappel 50 %) | R2, **R4** | 0 | 0 |
| C | 4/5 (rappel 80 %) | **R4** | 0 | 2 (« 50 ms », « 0,5 % ») |

Règle sans IA, à titre de comparaison : 3/4 (série A), 4/5 (série C).

**Analyse de l'erreur**
Le prompt contient deux consignes **contradictoires**. R4 (`GET /products`) est une régression de
queue : seules ~3 % des requêtes ralentissent, le p99 augmente fortement (+193 % en série A,
+1 191 % en série C), mais le test de Mann-Whitney, qui compare toute la distribution, donne
p = 1. L'IA a obéi à la règle « p ≥ 0,01 = bruit » et a écarté R4. Erreur reproduite sur deux
séries de mesures différentes : l'explication est confirmée.

Les « chiffres inventés » de la série C sont des **seuils** recopiés depuis le prompt (0,5 point
d'erreurs), signalés par le vérificateur automatique qui ne connaît que les mesures : limite du
vérificateur plutôt qu'hallucination.

**Changement prévu** : supprimer la règle sur la p-value, expliquer ce que mesure Mann-Whitney.

---

## Entrée 2 : prompts v2

**Changements**
- Suppression de « p-value ≥ 0,01 = bruit ».
- Explication : Mann-Whitney compare toute la distribution ; une p-value < 0,01 avec un p50 en
  hausse signale un ralentissement de la majorité des requêtes.
- Règle de queue : « un p99 en hausse de +100 % ou plus EST une régression, quelle que soit la p-value ».
- Méthode imposée : examiner chaque endpoint un par un.

**Résultats**

| Série | Trouvées | Ratée | Fausses alertes v1 → v2 | Test A/A |
|---|---|---|---|---|
| A | **4/4** (rappel 100 %) | – | 0 | propre : 0 alerte |
| B | **5/5**, R5 comprise | – | 0 | **perturbé : 7 fausses alertes** |
| C | 4/5 | **R3** (`/checkout`) | 0 | – |

**Analyse**
- La correction fonctionne : R4 et R2 trouvées (la règle sans IA rate R2, visible seulement sur la médiane).
- **Généralisation** : R5, ajoutée après l'écriture du prompt, est trouvée.
- **Test A/A perturbé (série B)** : pendant le 2e passage de la v1, le PC a ralenti ; les 7 endpoints
  paraissent 2 à 4 fois plus lents (+143 % à +357 %). L'IA (comme la règle sans IA) signale
  7 régressions alors que le code est identique : elle juge chaque endpoint isolément.
- **Instabilité** : en série C, le même prompt rate R3, trouvée en séries A et B. À température 0,
  la réponse n'est pas parfaitement reproductible.

**Changement prévu** : apprendre à l'IA à reconnaître une dégradation générale due à l'environnement.

---

## Entrée 3 : prompts v3

**Changements**
- Contrôle de l'environnement : si la grande majorité des endpoints se dégradent en même temps
  et dans des proportions comparables, la cause probable est la machine de test, pas le code.
- Nouveau verdict **`INCONCLUSIF`** (relancer le test) ; ne garder que les endpoints qui se
  dégradent nettement plus que les autres.
- Exemple chiffré volontairement différent des données réelles (+40 % à +60 %) pour ne pas
  « souffler » la réponse.
- Rédacteur : en cas d'`INCONCLUSIF`, dire que le test doit être relancé.
- Code adapté : l'agent, la porte CI et le tableau de bord acceptent `INCONCLUSIF`.

**Résultats**

| Série | Trouvées | Fausses alertes | Test A/A | Tentatives JSON |
|---|---|---|---|---|
| B | **5/5** | 0 | perturbé : **INCONCLUSIF, 0 alerte** | **3** |
| C | **5/5** | 0 | – | 1 |

**Analyse**
- Le piège de l'environnement est déjoué : 7 fausses alertes → 0.
- Non-régression vérifiée : toujours 5/5 sur v1 → v2.
- **Effet de bord** (série B) : deux réponses JSON cassées en fin de texte (« Unterminated string »,
  « Expecting ',' delimiter », vers le 2 900e caractère). Le prompt plus exigeant produit des
  réponses plus longues et plus fragiles. La boucle de validation a corrigé au 3e essai ;
  coût multiplié par 3 (≈ 26 000 tokens, 58,5 s de calcul, ≈ 6 min avec les limites de Groq).
- **Validation humaine des causes** (série B) : 1/5 juste (`/products` : latence de queue liée à un
  cache), 2/5 partielles (`/orders` : « base de données » sans identifier le N+1 ; `/checkout` :
  « logique de paiement » sans le timeout), 2/5 fausses (`/products/{id}`, `/users/{id}`).
  L'IA ne voit que les chiffres : elle sait **où** et **quand**, pas **pourquoi**.

---

## Entrée 4 : prompts v4 (version générique)

**Changements**
- Suppression de toute référence à ShopAPI (« examine les 7 endpoints » → « examine TOUS les endpoints »).
- Les « endpoints » peuvent être des URL ou des noms de transactions JMeter.
- Prise en compte d'un **contexte de l'application** facultatif (`--context`), utilisé seulement pour
  les causes, jamais à la place des mesures.

**Résultats**

| Application / série | Trouvées | Fausses alertes | Test A/A | Sévérités |
|---|---|---|---|---|
| ShopAPI (C) | **5/5** | 0 | **2 fausses alertes** | 40 % |
| Bibliothèque (C), avec contexte | **3/3** | 0 | 0 | 100 % |

**Analyse**
- Le prompt fonctionne sur une **application qu'il n'a jamais vue** (Bibliothèque).
- **Effet de bord découvert** sur l'A/A de ShopAPI : `GET /orders` p99 26,7 → 32,4 ms (+21 %) et
  `GET /search` p99 21,0 → 23,6 ms (+12 %), classés « mineure ». Le p99 ne repose que sur 1 %
  des requêtes (≈ 3 requêtes par endpoint) : quelques ms d'écart sont du hasard. Depuis la v2,
  le prompt n'a plus aucun critère de bruit pour le p99, et le barème « mineure = +10 à +25 % »
  s'applique sans condition. La règle sans IA résiste grâce à son seuil de +5 ms.

---

## Entrée 5 : prompts v5 (version retenue, par défaut)

**Changements**
- Régression de queue : p99 ≥ +100 % **et** ≥ +10 ms.
- **Bruit du p99/p95** : si la p-value Mann-Whitney est ≥ 0,01, une hausse de moins de +100 %
  ou de moins de +10 ms est du bruit.
- À l'inverse, un petit écart **très significatif** visible sur le p50 reste une régression (protège R2).
- Sévérité « mineure » seulement si l'écart est statistiquement significatif.
- Première version du seuil (« < 5 ms n'est jamais une régression ») abandonnée avant test :
  elle aurait effacé R2.

**Résultats (série C)**

| Test | Objectif | Résultat |
|---|---|---|
| ShopAPI v1 → v2 | 5/5 | **5/5**, 0 fausse alerte, 0 chiffre inventé, sévérités 60 % |
| ShopAPI A/A | 0 alerte | **0** |
| Bibliothèque v1 → v2 | 3/3 | **3/3**, sévérités 100 % |
| Bibliothèque A/A | 0 alerte | **0** |

Coût : ≈ 11 s de calcul, ≈ 11 000 tokens, 1 tentative.

**Analyse** : première version sans erreur sur les quatre tests. Le seul « chiffre inventé »
(« 5 ms », Bibliothèque) est un seuil cité dans le rapport, pas une mesure : limite du vérificateur.

---

## Entrée 6 : mesures JMeter et garde-fou de complétude (code, pas prompt)

**Contexte** : ShopAPI mesurée avec **JMeter 5.6.3** (`load/shopapi.jmx`, 10 utilisateurs, 60 s)
au lieu du générateur Python. Prompt v5 inchangé.

**Résultats** : 3 lancements de l'IA sur les **mêmes** mesures :

| Lancement | Trouvées | Oubliées |
|---|---|---|
| 1 | 1/5 | `/products`, `/products/{id}`, `/users/{id}`, `/checkout` |
| 2 | 4/5 | `POST /checkout` (erreurs) |
| 3 | 4/5 | `POST /checkout` (erreurs) |

Règle sans IA : 4/5 (rate R2).

**Analyse**
- Au 1er lancement, le **résumé** de l'IA cite orders, products, users et checkout, mais la liste
  `regressions` n'en contient qu'un ; `goulots` et `variations_ecartees` sont vides. C'est un
  **oubli**, pas un raisonnement : la réponse est valide en JSON mais incohérente.
- L'IA n'est **pas reproductible**, même à température 0.
- `POST /checkout` est souvent oublié : son temps de réponse ne change pas, seul son taux d'erreur
  augmente (2,22 %). L'IA privilégie les régressions de latence.
- Sur ces mesures, l'IA ne fait pas mieux que la règle statistique.

**Correction (dans le code de l'agent, pas dans le prompt)** : garde-fou de **complétude**.
Chaque écart que le détecteur statistique juge important doit être, soit listé dans `regressions`,
soit justifié dans `variations_ecartees`. Sinon, la réponse est renvoyée à l'IA avec le détail de
l'écart oublié. Testé avec un faux LLM qui oublie volontairement 3 régressions sur 4 : détecté
au 1er essai, corrigé au 2e.

**1er essai réel du garde-fou (mesures JMeter)**

| Tentative | Résultat |
|---|---|
| 1 | JSON coupé (« Unterminated string », caractère 1 338) |
| 2 | JSON valide mais `POST /checkout` toujours oublié, malgré le message du garde-fou |
| 3 | JSON coupé (« Expecting ',' delimiter », caractère 2 939) |

L'agent abandonnait alors **sans rien écrire**, et l'évaluation relisait l'analyse du lancement
précédent : résultat trompeur.

**Corrections de l'agent**
- La meilleure réponse valide mais incomplète est conservée ; les écarts non traités sont ajoutés
  par le garde-fou, marqués `"source": "garde-fou"` (tableau de bord : « ajouté par le garde-fou »).
- L'évaluation affiche deux scores : **IA + garde-fou** (le système) et **IA seule** (honnêteté).
- Les anciens résultats sont effacés au démarrage de l'agent.
- La raison d'arrêt du modèle (`finish_reason`) est enregistrée pour diagnostiquer les JSON coupés.

Testé avec un faux LLM : (1) oubli permanent → réponse gardée + 2 ajouts du garde-fou ;
(2) JSON toujours coupé → échec propre, aucun ancien fichier relu.

**2e essai réel (mesures JMeter)** : l'IA seule trouve **5/5** (aucun ajout du garde-fou), mais
l'agent affiche « réponse COUPÉE par le modèle » (`finish_reason = length`).

**Cause des JSON coupés depuis la v3** : chez Groq, la longueur maximale d'une réponse vaut
1 024 tokens par défaut ; `gpt-oss-120b` raisonne avant de répondre, et sa réflexion consomme
probablement une partie de ce budget (la documentation ne le précise pas). Les prompts v3 à v5, qui imposent
une réponse plus détaillée, dépassaient cette limite. **Correction** : l'agent demande
explicitement 4 096 tokens (`LLM_MAX_TOKENS`) ; option `LLM_REASONING_EFFORT` (low/medium/high).

**3e essai** : avec 4 096 tokens, l'analyste utilise **tout** le budget (arrêt `length`), mais son
JSON est complet (≈ 1 000 tokens) : environ **75 % des tokens servent à la réflexion cachée** du
modèle. Puis erreur **413** : Groq compte « message envoyé + réponse maximale demandée »
(4 770 + 4 096 = 8 865) dans la limite de 8 000 tokens par minute.
**Corrections** : résumé JSON envoyé sans espaces (−27 % de caractères) ; en cas de 413, l'agent
réduit automatiquement la longueur de réponse demandée et la retient pour les appels suivants.

**Limite** : le garde-fou ne protège que contre les oublis d'écarts que la règle voit ; il ne peut
pas forcer l'IA à trouver ce que la règle rate (R2).

---

## Entrée 7 : comparaison de commits, test de queue, Bonferroni, prompts v6

**Contexte** : nouvelle CI qui compare chaque nouveau commit à la version précédente (mêmes
réglages, `APP_VERSION=v1` des deux côtés : seules les modifications du code comptent).

**Problème découvert** : un commit qui ne modifie **que la documentation** (code identique) est
signalé en régression par la règle sans IA (`/users` p99 +1 720 %, `/products` +690 %,
`/products/{id}` +170 %). Test court (20 s, ≈ 100 requêtes par endpoint) : le p99 repose sur 1 ou
2 requêtes ; une seule requête lente isolée suffit. La règle « p99 ≥ +100 % = régression même sans
test significatif » (règle sans IA, et prompts v2 à v5) ne résiste pas aux tests courts.

**Corrections (analyse statistique)**
1. **Test de queue** : on compte les requêtes plus lentes que le p99 de la v1 dans chaque version
   et un test de Fisher dit si leur proportion a vraiment augmenté. Commit de doc : 0 → 4 requêtes
   lentes sur `/users` (p = 0,049, non significatif) ; R4 : 5 → 31 (p = 0,0000019).
2. **Correction de Bonferroni** : 7 endpoints testés à la fois → seuil 0,01 / 7. Supprime la
   fausse alerte restante du test A/A (`/products`, p = 0,0086).

| Comparaison (règle sans IA) | Avant | Après |
|---|---|---|
| Commit de documentation | 3 fausses alertes | **OK** |
| Test A/A | 1 fausse alerte | **OK** |
| ShopAPI v1 → v2 | R1, R4, R5 trouvées | R1, R4, R5 trouvées (inchangé) |
| Commit qui ralentit `/users` | – | **REGRESSION sur `/users` uniquement** |

**Prompts v6** : l'IA utilise le test de queue (`queue_lentes_v1/v2`, `queue_fisher_p_value`) au
lieu d'un p99 isolé, et le seuil corrigé `alpha_corrige_bonferroni`. **À valider** sur toutes les
données (ShopAPI v1 → v2 et A/A, Bibliothèque, JMeter, commits).

**Limite** : avec un test court, `/checkout` (≈ 2 % d'erreurs) n'est plus significatif après
correction ; il faut des tests d'au moins 60 s.

---

## Entrée 8 : réorganisation du projet (pas de changement de prompt)

L'outil (`outil/`), les applications testées (`projets-test/`) et les résultats (`resultats/`)
sont séparés : `projets-test/<app>/v1/` et `v2/` sont deux
vrais dossiers de code (plus de variable `APP_VERSION`) ; l'outil reçoit des chemins
(`perf_ia.py dossiers` ou `perf_ia.py commits`). Le code des versions est inchangé, les endpoints
aussi : les résultats précédents restent comparables. Vérifié après réorganisation (règle sans IA) :
ShopAPI v1 → v2 : R1, R4, R5 trouvées (R3 manquée sur un test de 40 s) ; A/A : OK ; Bibliothèque : 3/3 ;
commits : documentation → OK, commit lent → REGRESSION sur `/users/{id}` uniquement.

---

## Entrée 9 : JMeter devient le seul outil de mesure (pas de changement de prompt)

- **Avant** : deux moteurs de charge coexistaient : un générateur Python (`load_test.py`, piloté par
  des `scenario.json`, écrivant un JTL compatible JMeter) et JMeter (série « JMeter », entrée 6).
  Un générateur de scénario depuis Swagger/OpenAPI existait aussi.
- **Décision** : garder un seul moteur, **Apache JMeter**, outil réel et standard. Chaque application a
  un plan `.jmx` (paramétré par `-Jhost -Jport -Jusers -Jramp -Jduration`), référencé par
  `"plan_jmeter"` dans `perf-ia.json` ; l'outil lance JMeter en mode console et récupère le `.jtl`
  (+ rapport HTML). Le générateur Swagger est retiré : générer un plan de test par IA relève du sujet 10,
  pas du sujet 11 (lire et analyser les résultats).
- **Honnêteté sur l'historique** : les séries A à C (prompts v1 à v5) ont été mesurées avec le
  générateur Python. Les conclusions sur les prompts restent valables (mêmes régressions, même format
  JTL), mais les mesures finales (v6 sur ShopAPI + A/A, Bibliothèque, commits) sont refaites avec JMeter.
- **Prompts** : inchangés (v6 par défaut).

## Entrée 10 : version finale du prompt, goulots d'étranglement évalués et validation par les étudiants

- **Constat** : le sujet demande d'« identifier les goulots d'étranglement », mais jusqu'à la v6 le
  prompt les demandait en une ligne (« endpoints les plus lents ou qui limitent le débit »), sans
  définition, et **aucune métrique** ne vérifiait la réponse de l'IA. De même, seule la cause des
  régressions était validée à la main.
- **Code** : `analyze.py` calcule pour chaque endpoint la **part du temps total** de réponse
  (`part_temps_pct`) et une liste de **goulots de référence sans IA** (part >= 1,5 x la part
  équitable, ou p95 >= 2 x le p95 médian, ou >= 1 % d'erreurs). `evaluate.py` mesure la précision et
  le rappel des goulots cités par l'IA. Le tableau de bord ajoute un onglet **Validation par les
  étudiants** : chaque conclusion (verdict, régression, cause, goulot) est acceptée ou rejetée ;
  le taux de conclusions acceptées est enregistré dans `validation_humaine.json`.
- **Version finale du prompt** (= v6 + mission 4 réécrite) : un goulot est un endpoint qui consomme une part
  disproportionnée du temps total, OU nettement plus lent que les autres, OU qui échoue souvent ;
  un endpoint rapide et peu utilisé n'est pas un goulot même s'il a régressé ; chiffres exigés.
  Choix : décrire le critère en mots, sans recopier les seuils exacts de la règle, pour mesurer
  si l'IA sait l'appliquer plutôt que de lui donner la réponse.
- **Résultats (JMeter 5.6.3, 60 s, 10 utilisateurs, une exécution par configuration)** :

| Test | Règle sans IA | IA (version finale) | Goulots IA (P / R) | Validation étudiants |
|---|---|---|---|---|
| ShopAPI v1 → v2 | 3/5 (R2, R3 ratées) | **4/5**, 0 fausse alerte (R3 ratée) | 100 % / 67 % (oubli `/checkout`) | 9/11 acceptées |
| ShopAPI A/A | OK | OK, 0 fausse alerte | 100 % / 100 % | – |
| Bibliothèque v1 → v2 | 3/3 | **3/3**, 0 fausse alerte | 100 % / 100 % | 10/10 acceptées |
| Bibliothèque A/A | OK | `INCONCLUSIF`, 0 régression | 2 goulots cités, aucun attendu | rejetés |

  0 nombre inventé dans les 4 rapports (114 vérifiés) ; JSON valide du premier coup ; garde-fou
  sans ajout. Gain par rapport à la règle : R2 (+2 ms, très significatif) détectée par l'IA seule.
- **Effets de bord observés** :
  - l'IA cite des goulots même quand aucun endpoint ne se détache (A/A Bibliothèque), malgré la
    consigne « laisse la liste vide » ;
  - elle ne considère pas un endpoint qui échoue (1,9 % d'erreurs sur `/checkout`) comme un goulot
    quand ses temps restent normaux ;
  - la règle « dégradation générale → `INCONCLUSIF` » (v3) se déclenche sur un ralentissement
    léger et uniforme de la machine : réponse prudente mais différente du `OK` attendu.
- **Piste (non testée)** : v8 avec un seuil explicite pour les goulots et pour l'environnement ; à
  revalider sur tous les tests, comme chaque version.

## Entrée 11 : écart minimal de latence et usage du contexte (test réel sur Flaskr)

- **Constat** (Flaskr, application non utilisée pour écrire le prompt) : dans le test A/A, l'IA
  signale `GET /auth/login` (p90 13 → 15 ms, « mineure »). Elle justifie la cause par les
  « changements annoncés » du contexte, alors que les deux versions sont identiques. La règle sans IA,
  qui exige +5 ms, ne le signale pas.
- **Correction** : `analyze.py` transmet `ecart_min_latence_ms` (même seuil que la règle) ; le
  prompt impose cet écart minimal sur la métrique citée et précise que le contexte dit seulement
  où chercher une cause.
- **Résultat** : A/A Flaskr, précision de l'IA de 0 → 100 %. v1 → v2 Flaskr : rappel 100 %
  inchangé. Contrôle ShopAPI (v1 → v2 et A/A) : identique à avant (R2 toujours détectée, +8 ms sur
  le p50).
- **Reste** : `GET /auth/login` en v1 → v2 (p95 +13 ms) est un effet collatéral réel de la
  régression N+1 (serveur de développement partagé), compté comme fausse alerte par la vérité terrain.

## Entrée 12 : taille d'effet, médiane, petits échantillons, endpoints non comparés

- **Constat** : avec des centaines de requêtes, Mann-Whitney est « significatif » pour du simple
  bruit de machine. Exemples : A/A Bibliothèque, 6 endpoints sur 6 avec p < 0,003 ; A/A Flaskr,
  `GET /auth/login` avec p = 4e-07. Sur toutes les mesures disponibles, le delta de Cliff (déjà
  calculé mais inutilisé) sépare nettement les deux cas : bruit entre 0,09 et 0,16, vraies
  régressions entre 0,65 et 1,0.
- **Corrections (règle et prompt alignés)** :
  - Mann-Whitney n'est retenu que si `cliffs_delta >= 0,33` (effet « moyen »). Le test de queue
    n'est pas concerné.
  - Grâce à ce filtre, la règle accepte aussi un ralentissement de la MÉDIANE (p50 +10 % et +5 ms),
    ce qui couvre R2 de ShopAPI. Le garde-fou la rattrape désormais si l'IA l'oublie, ce qui est
    arrivé une fois pendant la vérification.
  - Moins de 30 requêtes dans une version : endpoint marqué `echantillon_insuffisant`, pas de
    conclusion sur sa latence ni sur un goulot (le test de Fisher sur les erreurs reste appliqué).
  - Les endpoints mesurés dans une seule version sont listés (`endpoints_non_compares`) au lieu
    d'être ignorés sans le dire.
- **Résultats (règle sans IA, v1 → v2)** : Flaskr, précision 75 → 100 % ; ShopAPI, rappel
  60 → 80 % ; Bibliothèque, 100 % ; Bakerydemo, inchangé. Les 4 tests A/A restent sans fausse
  alerte. Avec l'IA : Flaskr 100 % / 100 % (au lieu de 75 % / 100 %), ShopAPI 80 % (inchangé).
- **Reste** : l'IA ne cite pas toujours les endpoints non comparés dans son résumé, malgré la
  consigne.

## Synthèse

| Version | Problème corrigé | Effet de bord découvert |
|---|---|---|
| v1 | – | rate les régressions de queue (consigne contradictoire) |
| v2 | régressions de queue | piégée par une machine ralentie ; réponses pas toujours reproductibles |
| v3 | machine ralentie (`INCONCLUSIF`) | JSON plus souvent invalide, coût ×3 |
| v4 | prompt spécifique à ShopAPI | bruit du p99 pris pour une régression |
| v5 | bruit du p99 | oublis aléatoires sur les mesures JMeter |
| garde-fou | oublis silencieux (contrôle dans le code) | aucun constaté |
| v6 | fausses alertes du p99 sur tests courts (test de queue, Bonferroni) | non mesuré seul (remplacé par la version finale) |
| finale | goulots d'étranglement non définis ni évalués | cite des goulots même sans endpoint qui se détache ; `INCONCLUSIF` sur un léger ralentissement uniforme |

**Enseignements**
1. Une seule consigne mal formulée suffit à faire chuter le rappel (100 % → 50 %).
2. Chaque correction peut créer un effet de bord : toute nouvelle version doit être revalidée sur
   **tous** les tests (v1 → v2, A/A, autre application).
3. Il faut tester sur une application qui n'a pas servi à écrire le prompt (risque de sur-adaptation).
4. Les tests A/A sont indispensables : ils ont révélé deux problèmes invisibles sur v1 → v2.
5. La validation automatique du JSON et la vérification des chiffres sont indispensables.
6. L'IA détecte bien, mais explique mal les causes sans accès au code : la validation humaine reste nécessaire.
7. Un seul passage de l'IA n'est pas fiable (oublis, non-reproductibilité) : il faut des garde-fous
   déterministes autour d'elle, et ne pas lui confier seule une décision automatique.

**Limites** : applications créées pour le projet avec régressions injectées simples ; une seule
machine ; une ou deux exécutions par configuration (stabilité peu mesurée) ; sévérités attendues
de ShopAPI fixées avant les mesures.

# perf-ia : analyse de performance et détection de régressions par IA (sujet 11)

**Apache JMeter** exécute le test de charge de deux versions d'une application et produit des
fichiers **JTL** ; **Python/pandas** calcule temps de réponse, percentiles, débit et taux d'erreurs ;
une **IA** (LLM) identifie les goulots d'étranglement, détecte les **régressions** et rédige un rapport ;
ses conclusions sont **évaluées** (vérité terrain, détecteur statistique sans IA, vérification des
chiffres, tests A/A) et **validées par les étudiants**.

```
perf-ia/
├── outil/          l'outil : on lui donne des CHEMINS (dossiers, commits ou fichiers JTL)
├── projets-test/   les systèmes sous test (code v1/ et v2/, plan JMeter .jmx, configuration)
├── resultats/      les résultats des expériences (un dossier par expérience)
├── .github/        les pipelines CI (emplacement imposé par GitHub)
└── .streamlit/     le thème du tableau de bord
```

Toutes les commandes se lancent **depuis la racine** du dépôt.

```
 version de référence ─┐                          plan JMeter (.jmx)
 (dossier ou commit)   ├─► démarrage (perf-ia.json) ─► APACHE JMETER ─► v1.jtl, v2.jtl
 nouvelle version     ─┘                                   (+ rapports HTML JMeter)
                                                                     │
                       outil/analysis/analyze.py (pandas, scipy) ◄───┘
                       percentiles, débit, erreurs, Mann-Whitney, test de queue, Fisher, Bonferroni
                          │                                   │
                    summary.json                baseline.json (règle sans IA : régressions + goulots)
                          │
                 outil/ai/agent.py : ANALYSTE (JSON validé + garde-fou) ─► RÉDACTEUR (rapport)
                          │
          outil/evaluation/evaluate.py ◄── ground_truth.json (régressions injectées, jamais vue par l'IA)
                          │
       outil/dashboard/app.py (Streamlit) :          GitHub Actions (--gate) :
       graphiques + VALIDATION PAR LES ÉTUDIANTS     pipeline rouge si régression
```

## 1. Les systèmes sous test (`projets-test/`)

```
projets-test/
├── shopapi/            API e-commerce (FastAPI + SQLite)
│   ├── v1/main.py        version de référence
│   ├── v2/main.py        5 régressions injectées (R1 à R5)
│   ├── shopapi.jmx       plan de test JMeter (7 requêtes, mix de trafic aléatoire)
│   ├── perf-ia.json      comment démarrer une version, durée, nombre d'utilisateurs
│   └── ground_truth.json régressions injectées (pour évaluer l'IA)
├── bibliotheque/       API de bibliothèque : mêmes fichiers + contexte.md (3 régressions B1 à B3)
└── petclinic/          Spring PetClinic REST (Java, projet GitHub externe) : plan JMeter + configuration
```

| Régression ShopAPI (v2) | Cause | Signature |
|---|---|---|
| R1 `GET /orders/{user_id}` | requêtes N+1 | latence ×10 |
| R2 `GET /products/{id}` | cache supprimé | médiane plus élevée (p95 presque inchangé) |
| R3 `POST /checkout` | timeout de paiement trop court | ~3 % d'erreurs HTTP 500 |
| R4 `GET /products` | recalcul synchrone sur ~3 % des requêtes | seulement la queue (p99) |
| R5 `GET /users/{id}` | journal d'audit synchrone (+30 ms) | latence ; ajoutée après l'écriture du prompt v2 |
| `GET /categories`, `GET /search` | inchangés | endpoints témoins |

Voir ce qui change : `git diff --no-index projets-test/shopapi/v1/main.py projets-test/shopapi/v2/main.py`

## 2. Installation

1. **Python 3.10+** :
   ```bash
   python -m venv .venv
   # Windows : .venv\Scripts\activate      Linux/macOS : source .venv/bin/activate
   pip install -r outil/requirements.txt
   ```
2. **Apache JMeter 5.6.3** (Java 8+ requis) : télécharger `apache-jmeter-5.6.3.zip` sur
   [jmeter.apache.org](https://jmeter.apache.org), décompresser par exemple dans `C:\`.
   perf-ia le trouve tout seul dans `C:\apache-jmeter-*\bin` ou dans le PATH ; sinon :
   `$env:JMETER="C:\apache-jmeter-5.6.3\bin\jmeter.bat"`.

## 3. Choisir un modèle d'IA

| Option | Coût | Configuration |
|---|---|---|
| **Groq** (cloud, utilisé pour les résultats) | offre gratuite | `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=openai/gpt-oss-120b`, `LLM_API_KEY=...`, `LLM_REASONING_EFFORT=low` |
| **Ollama** (local) | gratuit | `ollama pull qwen2.5:7b`, puis `LLM_PROVIDER=ollama`, `LLM_MODEL=qwen2.5:7b` |
| **Claude** | payant | `LLM_PROVIDER=anthropic`, `LLM_MODEL=<nom du modèle>`, `LLM_API_KEY=...` |

**Configuration une fois pour toutes : fichier `.env`.** Copiez `.env.exemple` sous le nom `.env`
(à la racine du projet) et complétez-le (modèle, clé, et `JMETER` si besoin). L'outil le lit
automatiquement. `.env` est dans `.gitignore` : il n'est jamais envoyé sur GitHub (vérifier avec
`git status`). Ne mettez jamais la clé dans `.env.exemple`. Une variable définie dans le terminal
(`$env:LLM_MODEL="..."`) ou par la CI (secret `LLM_API_KEY`) est prioritaire sur le fichier.

Remarques : vérifier que le nom du modèle est toujours valide chez le fournisseur ; `LLM_MAX_TOKENS`
(4 096 par défaut) fixe la longueur maximale des réponses ; en cas de limite de débit (429) ou de
requête trop grosse (413), l'agent attend ou réduit la réponse demandée ; derrière un antivirus qui
inspecte le HTTPS, l'agent utilise les certificats du système (`truststore`).

## 4. Les commandes

### 4.1 Comparer deux dossiers (évaluation de l'IA)

```bash
python outil/perf_ia.py dossiers --base projets-test/shopapi/v1 --head projets-test/shopapi/v2 \
       --config projets-test/shopapi/perf-ia.json --aa --out resultats/dernier
# raccourci : python outil/run_pipeline.py      (ou --app bibliotheque)
```

Pour chaque version : démarrage, test de charge **JMeter** (`.jtl` + rapport HTML dans
`rapport_jmeter_v1/`), arrêt ; les deux versions ne tournent jamais en même temps. `--aa` ajoute un
2e passage de la v1 (test A/A). Si la configuration cite une `verite_terrain`, l'IA est évaluée.

### 4.2 Comparer deux commits d'un dépôt Git (ce que fait la CI)

```bash
python outil/perf_ia.py commits --project . --base HEAD~1 --config projets-test/shopapi/perf-ia.json
```

Git extrait la version de référence dans un dossier temporaire (votre dossier n'est pas modifié) ;
`--head` désigne la nouvelle version (par défaut : le dossier de travail) ; `dossier_app` (config)
indique le sous-dossier de l'application. Testé : commit de documentation → **OK** ; commit ajoutant
un contrôle lent sur `/users/{id}` → **REGRESSION sur `/users/{id}` uniquement**.

### 4.3 Analyser des fichiers JTL déjà produits par JMeter

```bash
python outil/perf_ia.py compare --baseline v1.jtl --candidate v2.jtl --out resultats/mon_analyse
```

### 4.4 Voir les résultats

```bash
streamlit run outil/dashboard/app.py -- --results resultats/dernier
```

Options utiles : `--no-ai` (règle statistique seule), `--gate` (code de sortie 1 si `REGRESSION` ou
`INCONCLUSIF`), `--prompts v6`, `--users`, `--duration`, `--no-html` (sans rapport HTML JMeter).

## 5. Tester un autre projet (par exemple téléchargé depuis GitHub)

1. **Télécharger** le projet : `git clone https://github.com/spring-petclinic/spring-petclinic-rest C:\projets\petclinic`
2. **Écrire son plan de test JMeter** (`.jmx`), par exemple dans l'interface graphique de JMeter, en
   paramétrant l'hôte, le port, les utilisateurs et la durée par `${__P(host)}`, `${__P(port)}`,
   `${__P(users)}`, `${__P(ramp)}`, `${__P(duration)}` (voir `projets-test/*/*.jmx`).
3. **Écrire `perf-ia.json`** (commande de démarrage, URL de vérification…), voir `projets-test/petclinic/`.
4. **Lancer** :
   ```bash
   python outil/perf_ia.py commits --project C:\projets\petclinic --base HEAD~1 --config projets-test\petclinic\perf-ia.json --out resultats\petclinic
   ```

Format de `perf-ia.json` :

```json
{
  "demarrage": "{python} -m uvicorn main:app --port {port}",
  "demarrage_windows": "(facultatif) commande sous Windows",
  "env": {"SERVER_PORT": "{port}"},
  "plan_jmeter": "shopapi.jmx",
  "contexte": "contexte.md",
  "verite_terrain": "ground_truth.json",
  "verification": "/health",
  "attente_demarrage_s": 60,
  "utilisateurs": 10, "montee_s": 5, "duree_s": 60,
  "dossier_app": "(mode commits) sous-dossier de l'application dans le dépôt"
}
```

JMeter fonctionne avec toute application accessible par le réseau (API REST, sites web, SOAP,
bases de données…), quel que soit son langage. Limites : pas de mesure du rendu dans le navigateur ;
pas d'évaluation de l'IA sans vérité terrain (seul le test A/A reste mesurable).

## 6. Intégration continue (GitHub Actions)

| Fichier | Déclenchement | Ce qu'il compare |
|---|---|---|
| `.github/workflows/perf-commits.yml` | **chaque push / pull request** modifiant `projets-test/shopapi/v1` | **nouveau commit contre version précédente** |
| `.github/workflows/performance.yml` | manuel (onglet Actions) | évaluation : dossiers `v1/` contre `v2/` (ShopAPI ou Bibliothèque), avec A/A |
| `projets-test/petclinic/ci-github-exemple.yml` | modèle à copier dans un autre projet | nouveau commit contre version précédente |

Les pipelines installent Java et JMeter, lancent la comparaison, publient le rapport de l'IA dans le
résumé du job, gardent les résultats (dont les rapports HTML JMeter) en artefact, et **échouent en cas
de régression** (option `--gate` : code de sortie 1 si le verdict est `REGRESSION` ou `INCONCLUSIF`). Clé de l'IA : *Settings → Secrets and variables → Actions → `LLM_API_KEY`*.
Pipelines écrits en YAML (« Pipeline as Code ») : versionnés et relus comme le reste du projet.

## 7. Les prompts

| Version | Changement | Raison |
|---|---|---|
| `v1` | version initiale | – |
| `v2` | explication du test de Mann-Whitney ; p99 ≥ +100 % = régression ; examen endpoint par endpoint | la v1 écartait les régressions de queue (R4) à cause de la p-value |
| `v3` | contrôle de l'environnement : dégradation générale → `INCONCLUSIF` | la v2 donnait 7 fausses alertes sur un test A/A perturbé |
| `v4` | version générique + contexte facultatif | utilisation sur n'importe quelle application |
| `v5` | seuil de bruit du p99 ; « mineure » seulement si significatif | 2 fausses alertes (p99 +12 % et +21 %) sur un test A/A |
| `v6` | test de queue (proportion de requêtes lentes) au lieu d'un p99 isolé ; seuil de Bonferroni | tests courts : un p99 à +1 700 % causé par 1 ou 2 requêtes déclenchait de fausses alertes |
| `v7` (par défaut) | définition précise d'un goulot d'étranglement (part du temps total, p95, erreurs), chiffres exigés | les goulots n'étaient pas définis ni évalués |

Toute nouvelle version doit être revalidée sur toutes les données. Détail : `prompts/journal_prompts.md`.
Verdicts : `OK`, `REGRESSION`, `INCONCLUSIF` (mesures non fiables, relancer le test).

## 8. Comment l'IA est évaluée

| Métrique | Calcul |
|---|---|
| Précision / rappel | régressions signalées vraies / régressions injectées trouvées |
| Fausses alertes A/A | alertes sur v1 contre v1 (doit valoir 0) |
| IA seule / IA + garde-fou | score sans et avec les ajouts du garde-fou |
| Chiffres (JSON) | chaque valeur citée comparée au calcul pandas |
| Chiffres (rapport) | présents / seuils du prompt / **calculés par l'IA mais exacts** / **introuvables** |
| Sévérité | sévérité de l'IA = sévérité attendue |
| **Goulots d'étranglement** | précision / rappel des goulots cités par l'IA, comparés aux goulots de référence calculés sans IA (voir ci-dessous) |
| **Validation par les étudiants** | chaque conclusion (verdict, régression, cause, goulot) acceptée ou rejetée dans le tableau de bord → taux de conclusions acceptées (`validation_humaine.json`) |
| Coût | tokens, durée, tentatives, raison d'arrêt du modèle |
| Comparaison | mêmes métriques pour la règle statistique sans IA |

**Goulot de référence (sans IA)**, dans la nouvelle version : un endpoint qui consomme au moins
1,5 fois sa part « équitable » du temps total de réponse (100 % / nombre d'endpoints), **ou** dont le
p95 vaut au moins 2 fois le p95 médian des endpoints (et +5 ms), **ou** qui échoue sur au moins 1 %
des requêtes. Seuils dans `analysis/analyze.py` (`SEUILS`). Limite : c'est une définition parmi
d'autres ; la validation par les étudiants la complète.

## 9. Choix d'architecture

- **Outil séparé des applications testées** : on lui donne des chemins (dossiers ou commits), il ne contient aucun code d'application.
- **JMeter pour les mesures** : l'outil de test de charge de référence ; chaque application a son plan `.jmx`, lancé automatiquement en mode console.
- **Python calcule, l'IA interprète** : un JTL fait des milliers de lignes et un LLM se trompe en calcul ; il ne reçoit qu'un résumé compact.
- **Statistiques robustes** : Mann-Whitney (toute la distribution), test de queue (proportion de requêtes lentes), Fisher (erreurs), correction de Bonferroni (plusieurs endpoints testés à la fois).
- **Deux rôles** (analyste puis rédacteur), JSON validé et renvoyé au modèle en cas d'erreur.
- **Garde-fou de complétude** : chaque écart jugé important par la règle statistique doit être listé ou justifié par l'IA ; sinon il est ajouté et marqué « ajouté par le garde-fou ». L'IA et la règle se surveillent mutuellement.
- **Vérité terrain par injection de défauts**, **test A/A**, **détecteur sans IA** comme référence.

## 10. Le tableau de bord

`streamlit run outil/dashboard/app.py -- --results resultats/dernier` : verdict et indicateurs ; comparaison par
endpoint ; distribution (courbe des percentiles) ; évolution dans le temps ; rapport de l'IA ;
évaluation (précision/rappel des régressions et des goulots, chiffres, coût) ; **validation par les
étudiants** : chaque conclusion de l'IA est acceptée ou rejetée, avec un commentaire et la décision
finale de livraison, enregistrées dans `validation_humaine.json`. Bascule sur le test A/A
dans la barre latérale ; versions comparées (dossiers ou commits) affichées.

## 11. Résultats obtenus

Modèle `openai/gpt-oss-120b` (Groq), température 0, Windows, application et outil de mesure
sur le même PC, 10 utilisateurs virtuels. Les premières séries (prompts v1 à v5) ont été mesurées
avec un premier générateur de charge en Python, compatible JTL, remplacé ensuite par JMeter ; la série
« JMeter » ci-dessous et les mesures finales sont produites par JMeter.

**Mesures finales : JMeter 5.6.3, prompts v7** (60 s par version, 10 utilisateurs, une exécution
par configuration ; résultats dans `resultats/shopapi_v7/` et `resultats/bibliotheque_v7/`)

| | ShopAPI v1 → v2 | ShopAPI A/A | Bibliothèque v1 → v2 | Bibliothèque A/A |
|---|---|---|---|---|
| Régressions, règle sans IA | 3/5 (ratées : R2, R3) | 0 fausse alerte | 3/3 | 0 fausse alerte |
| Régressions, **IA** | **4/5** (ratée : R3) | **0 fausse alerte**, verdict OK | **3/3** | 0 fausse alerte, mais verdict `INCONCLUSIF` |
| Garde-fou (ajouts) | 0 | 0 | 0 | 0 |
| Goulots, IA (précision / rappel) | 100 % / 67 % (oubli : `/checkout`) | 100 % / 100 % | 100 % / 100 % | 2 goulots cités, aucun attendu |
| Chiffres JSON exacts | 100 % | 100 % | 100 % | 100 % |
| Nombres inventés dans le rapport | 0 / 35 | 0 / 19 | 0 / 42 | 0 / 18 |
| Sévérités correctes | 1/4 | – | 3/3 | – |
| **Validation par les étudiants** | **9/11 conclusions acceptées** (2 causes fausses) | | **10/10** | verdict et 2 goulots rejetés |
| Coût | 1 tentative, ~8 s | | 1 tentative, ~8 s | |

- **L'IA fait mieux que la règle sur ShopAPI** : elle trouve R2 (+2 ms seulement, mais très
  significatif sur la majorité des requêtes), que la règle ignore (écart < 5 ms).
- **R3 (1,9 % d'erreurs sur `/checkout`) est ratée par les deux** : trop peu d'erreurs en 60 s pour
  passer le seuil statistique corrigé ; un test plus long est nécessaire.
- **Bibliothèque A/A** : tous les endpoints ont un peu ralenti au 2e passage (machine) ; la règle dit
  OK, l'IA répond `INCONCLUSIF` (prudent, aucune régression signalée) et cite 2 goulots qui ne se
  détachent pas : rejetés par les étudiants.
- **Causes** : sans contexte (ShopAPI), 2 causes sur 4 fausses ; avec `contexte.md` (Bibliothèque),
  3/3 acceptées, l'IA reformulant surtout les changements annoncés dans le contexte.
- **Sévérités ShopAPI** : l'IA applique les seuils du prompt (≥ +100 % = critique) alors que la
  sévérité attendue de R4 et R5 (« majeure ») a été fixée avant les mesures : écart de définition.

**Séries précédentes (mise au point des prompts)**

**ShopAPI (application d'entraînement des prompts, R1 à R5)**

| | Règle sans IA | IA v1 | IA v2 | IA v3 | IA v4 | IA v5 |
|---|---|---|---|---|---|---|
| Régressions trouvées | 4/5 | 4/5 | 4/5 | 5/5 | 5/5 | **5/5** |
| Ratée | R2 | R4 | R3 | – | – | – |
| Fausses alertes v1 → v2 | 0 | 0 | 0 | 0 | 0 | **0** |
| Test A/A (fausses alertes) | 0 | – | – | – | 2 | **0** |
| Chiffres inventés (rapport) | – | 2 | 0 | 0 | 0 | **0** |
| Sévérités correctes | – | 50 % | 25 % | 40 % | 40 % | **60 %** |

**Bibliothèque (application de contrôle, jamais utilisée pour écrire les prompts, B1 à B3)** :
règle 3/3 ; IA v4 et v5 : 3/3, 0 fausse alerte en A/A, sévérités 100 %.

**ShopAPI mesurée avec JMeter 5.6.3**, prompt v5 : avant le garde-fou, 1/5, 4/5, 4/5 sur les mêmes
mesures (oublis, surtout `POST /checkout`) ; après le garde-fou et l'allongement des réponses : 5/5
à chaque lancement ; avec `LLM_REASONING_EFFORT=low` : 5/5, −44 % de tokens, plus de réponse coupée.
Règle sans IA : 4/5.

**Test A/A perturbé** (machine ralentie pendant la mesure) : règle 7 fausses alertes, IA v2 7, IA v3 0 (`INCONCLUSIF`).

**Causes** (validation humaine, IA v3) : 1/5 juste, 2/5 partielles, 2/5 fausses.

**Comparaison de commits** (règle, avec test de queue et Bonferroni) : commit de documentation → OK ;
commit lent → REGRESSION sur le seul endpoint modifié.

Limites : applications créées pour le projet, régressions injectées simples, une seule machine,
peu d'exécutions par configuration ; sévérités attendues de ShopAPI fixées avant les mesures.

## 12. Arborescence

```
outil/
├── perf_ia.py                 commande principale : dossiers / commits / compare
├── run_pipeline.py            démo : projets-test/<app> v1 contre v2 avec A/A
├── env_local.py               lecture du fichier .env (clé de l'IA, JMeter)
├── requirements.txt
├── jmeter/jmeter.py           lancement d'Apache JMeter (plan .jmx -> .jtl + rapport HTML)
├── analysis/analyze.py        statistiques + règle sans IA (régressions et goulots)
├── ai/agent.py                analyste + rédacteur, validation JSON, garde-fou, trace
├── prompts/                   prompts v1 à v7 + journal de prompts
├── evaluation/evaluate.py     précision, rappel, chiffres, sévérité, coût
├── evaluation/ground_truth_aa.json   vérité terrain du test A/A
├── dashboard/app.py           tableau de bord Streamlit
└── tools/compare_versions.py  démarrage des versions + JMeter + analyse (dossiers / commits)
projets-test/                  systèmes sous test (code, plan JMeter, configuration)
resultats/                     dernier/ (dernier lancement, non versionné) + un dossier par expérience
.github/workflows/             CI : perf-commits.yml (chaque push), performance.yml (évaluation)
```
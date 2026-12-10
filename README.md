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
├── bakerydemo/         VRAIE application GitHub : Wagtail Bakery Demo (Django), voir section 5.1
│   ├── preparer_bakerydemo.py  clone le projet, tag perf-v1, ajoute 4 commits « nouvelle version » (perf-v2)
│   ├── bakerydemo.jmx    plan JMeter (10 types de requêtes, 30 pages réelles, pages HTML + API REST)
│   └── perf-ia.json, contexte.md, ground_truth.json (régressions K1 à K4)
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

**Configuration une fois pour toutes : fichier `.env`.** Copiez `.env.exemple` sous le nom `.env`
(à la racine du projet) et complétez-le (modèle, clé, et `JMETER` si besoin). L'outil le lit
automatiquement. `.env` est dans `.gitignore` : il n'est jamais envoyé sur GitHub (vérifier avec
`git status`). Ne mettez jamais la clé dans `.env.exemple`. Une variable définie dans le terminal
(`$env:LLM_MODEL="..."`) ou par la CI (secret `LLM_API_KEY`) est prioritaire sur le fichier.

Remarques : vérifier que le nom du modèle est toujours valide chez le fournisseur ; `LLM_MAX_TOKENS`
(4 096 par défaut) fixe la longueur maximale des réponses ; en cas de limite de débit (429) ou de
requête trop grosse (413), l'agent attend ou réduit la réponse demandée ; derrière un antivirus qui
inspecte le HTTPS, l'agent utilise les certificats du système (`truststore`).

## 4. Les commandes : deux phases

Le travail se fait en **deux phases bien séparées** (aussi dans l'interface : pages 3 et 4).

### Phase 1 : mesurer chaque version avec JMeter → un fichier `.jtl` par version

```bash
python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v1 --jtl resultats/shopapi/v1.jtl
python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v2 --jtl resultats/shopapi/v2.jtl
# facultatif, test A/A : la v1 une 2e fois
python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v1 --jtl resultats/shopapi/v1_bis.jtl
```

Une version peut aussi être un **commit** : `--projet C:\projets\bakerydemo --commit perf-v1` au lieu de
`--dossier`. Pour chaque version, le script affiche chaque étape : (extraction du commit), préparation,
démarrage de l'application, préchauffage, **la commande JMeter exacte**, arrêt. Il écrit le `.jtl` et
le rapport HTML de JMeter (`rapport_jmeter_v1/index.html`).

On peut aussi tout faire **à la main** (deux terminaux) : démarrer l'application, puis
```bash
jmeter -n -t projets-test/shopapi/shopapi.jmx -l resultats/shopapi/v1.jtl -Jhost=127.0.0.1 -Jport=8101 -Jusers=10 -Jramp=5 -Jduration=60 -Jjmeter.save.saveservice.output_format=csv -e -o resultats/shopapi/rapport_jmeter_v1
```

### Phase 2 : analyser les deux `.jtl` (statistiques + IA + évaluation)

```bash
python outil/perf_ia.py compare --baseline resultats/shopapi/v1.jtl --candidate resultats/shopapi/v2.jtl \
       --aa resultats/shopapi/v1_bis.jtl --ground-truth projets-test/shopapi/ground_truth.json --out resultats/shopapi
```

Options : `--context` (description de l'application, pour l'IA), `--ground-truth` (régressions connues,
pour noter l'IA), `--no-ai` (règle statistique seule), `--gate` (code de sortie 1 si `REGRESSION` ou
`INCONCLUSIF`).

### Voir les résultats

```bash
streamlit run outil/demo/app.py                                     # interface complète
streamlit run outil/dashboard/app.py -- --results resultats/shopapi  # tableau de bord seul
```

### Les deux phases enchaînées (ce que fait la CI)

Pour la CI, une seule commande enchaîne les deux phases :
```bash
python outil/perf_ia.py commits --project . --base HEAD~1 --config projets-test/shopapi/perf-ia.json --gate
python outil/perf_ia.py dossiers --base projets-test/shopapi/v1 --head projets-test/shopapi/v2 --config projets-test/shopapi/perf-ia.json --aa
```
Les deux versions ne tournent jamais en même temps ; Git extrait les commits dans un dossier temporaire
(votre dossier n'est pas modifié).

## 5. Tester un autre projet (par exemple téléchargé depuis GitHub)

**Depuis l'interface** (le plus simple) : `streamlit run outil/demo/app.py`, page « 2. Applications testées »,
onglet **➕ Ajouter une application**. On y dépose le plan JMeter (`.jmx`), on indique la commande de démarrage
(avec `{port}`), la durée et le nombre d'utilisateurs ; l'outil vérifie le plan (il doit lire
`${__P(host,...)}` et `${__P(port,...)}`), puis crée `projets-test/<nom>/` et son `perf-ia.json`. À la page
« 3. Mesurer avec JMeter », on indique ensuite où se trouve le code : un dépôt Git cloné (deux commits à
comparer) ou deux dossiers.

**À la main** (même résultat) :

1. **Télécharger** le projet : `git clone <url> C:\projets\monapp`
2. **Écrire son plan de test JMeter** (`.jmx`), par exemple dans l'interface graphique de JMeter, en
   paramétrant l'hôte, le port, les utilisateurs et la durée par `${__P(host)}`, `${__P(port)}`,
   `${__P(users)}`, `${__P(ramp)}`, `${__P(duration)}` (voir `projets-test/*/*.jmx`).
3. **Écrire `perf-ia.json`** (commande de démarrage, URL de vérification…), voir `projets-test/shopapi/`.
4. **Lancer** :
   ```bash
   python outil/perf_ia.py commits --project C:\projets\monapp --base HEAD~1 --config projets-test\monapp\perf-ia.json --out resultats\monapp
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

### 5.1 Démonstration sur une vraie application : Wagtail Bakery Demo

[wagtail/bakerydemo](https://github.com/wagtail/bakerydemo) est le site de démonstration officiel du
CMS Wagtail (Python, Django, SQLite) : blog, fiches de pains, boulangeries, recettes, recherche, API REST.
Les régressions ne sont plus écrites dans un dossier `v2/` : ce sont **4 vrais commits** sur le vrai
projet (gabarit du blog sans cache, « pains similaires » en N+1, numéro de rue qui plante sur certaines
adresses, suggestions de recherche recalculées toutes les 10 recherches), et perf-ia compare **deux
commits Git**.

```bash
# 1. une seule fois : clone, commit de référence (tag perf-v1), 4 commits (tag perf-v2), dépendances
python projets-test/bakerydemo/preparer_bakerydemo.py C:\projets\bakerydemo
# 2. phase 1 : mesurer chaque commit avec JMeter (environ 3 min par version)
python outil/mesurer.py --config projets-test/bakerydemo/perf-ia.json --projet C:\projets\bakerydemo --commit perf-v1 --jtl resultats/bakerydemo/v1.jtl
python outil/mesurer.py --config projets-test/bakerydemo/perf-ia.json --projet C:\projets\bakerydemo --commit perf-v2 --jtl resultats/bakerydemo/v2.jtl
python outil/mesurer.py --config projets-test/bakerydemo/perf-ia.json --projet C:\projets\bakerydemo --commit perf-v1 --jtl resultats/bakerydemo/v1_bis.jtl
# 3. phase 2 : analyser les .jtl (statistiques + IA + évaluation)
python outil/perf_ia.py compare --baseline resultats/bakerydemo/v1.jtl --candidate resultats/bakerydemo/v2.jtl --aa resultats/bakerydemo/v1_bis.jtl --ground-truth projets-test/bakerydemo/ground_truth.json --context projets-test/bakerydemo/contexte.md --out resultats/bakerydemo
```

Pour chaque version, l'outil crée la base SQLite et charge les données (`preparation`), démarre le site
avec **waitress** (serveur web de production) en réglages de production, appelle une fois chaque page
(`prechauffage` : les images sont générées avant la mesure), puis lance JMeter. Python 3.12 ou plus :
dernière version du projet (Wagtail 8.1, Django 6) ; Python 3.10/3.11 : commit plus ancien (Wagtail 7.2,
Django 5.2), choisi automatiquement. Les mesures dépendent de la machine : un PC chargé (autres
programmes ouverts) rend les petites régressions plus difficiles à voir.

## 6. Intégration continue (GitHub Actions)

| Fichier | Déclenchement | Ce qu'il compare |
|---|---|---|
| `.github/workflows/perf-commits.yml` | **chaque push / pull request** modifiant `projets-test/shopapi/v1` | **nouveau commit contre version précédente** |
| `.github/workflows/performance.yml` | manuel (onglet Actions) | évaluation : dossiers `v1/` contre `v2/` (ShopAPI ou Bibliothèque), avec A/A |

Les pipelines installent Java et JMeter, lancent la comparaison, publient le rapport de l'IA dans le
résumé du job, gardent les résultats (dont les rapports HTML JMeter) en artefact, et **échouent en cas
de régression** (option `--gate` : code de sortie 1 si le verdict est `REGRESSION` ou `INCONCLUSIF`). Clé de l'IA : *Settings → Secrets and variables → Actions → `LLM_API_KEY`*.
Pipelines écrits en YAML (« Pipeline as Code ») : versionnés et relus comme le reste du projet.

## 7. Le prompt de l'IA

Deux fichiers, un par rôle de l'IA :

| Fichier | Rôle |
|---|---|
| `outil/prompts/analyste.md` | lit le résumé statistique et répond en JSON : verdict, régressions, goulots, causes probables |
| `outil/prompts/redacteur.md` | transforme ce JSON en rapport synthétique |

Le prompt a été amélioré pas à pas, chaque fois à partir d'une erreur **mesurée** de l'IA :

1. expliquer les tests statistiques et examiner les endpoints un par un (régressions de queue oubliées) ;
2. dégradation de tous les endpoints en même temps → verdict `INCONCLUSIF` (fausses alertes quand la
   machine était lente) ;
3. prompt générique, valable pour n'importe quelle application, avec une description facultative ;
4. ignorer le bruit du p99 (fausses alertes sur un test A/A) ;
5. test de queue et seuil de Bonferroni (fausses alertes sur des tests courts) ;
6. définition précise d'un goulot d'étranglement, avec les chiffres qui le prouvent.

Le détail (avant, problème mesuré, changement, résultat) est dans le **journal de prompts**,
`outil/prompts/journal_prompts.md`. Verdicts : `OK`, `REGRESSION`, `INCONCLUSIF` (mesures non
fiables, relancer le test).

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

## 10. L'interface de démonstration et le tableau de bord

```bash
streamlit run outil/demo/app.py
```

Une seule application Streamlit pour présenter tout le travail. L'interface et le tableau de bord demandent
une connexion : `admin` / `admin` par défaut (modifiable avec `APP_USER` et `APP_PASSWORD` dans `.env`).

| Page | Contenu |
|---|---|
| Le projet | le sujet, le pipeline, les chiffres clés calculés à partir de `resultats/` |
| Applications testées | plans JMeter (part du trafic de chaque requête), configuration, vérité terrain, différences de code v1/v2, commits de Bakery Demo (et leur code) ; préparation de Bakery Demo en un clic |
| Mesurer avec JMeter | phase 1 : un bouton par version (v1, v2, v1 bis pour le test A/A), le journal de JMeter en direct, et les commandes équivalentes pour le terminal |
| Analyser les .jtl (IA) | phase 2 : choisir les deux `.jtl` (ou les déposer), la vérité terrain éventuelle, puis analyser |
| Résultats et validation | le tableau de bord ci-dessous, avec le choix de l'expérience |
| Bilan de l'IA | toutes les expériences : IA contre règle sans IA, goulots, hallucinations, A/A, validation, coût |
| Le prompt de l'IA | les deux prompts (analyste, rédacteur) et le journal de prompts |
| Intégration continue | les pipelines, le lien vers GitHub Actions, l'import d'un artefact de CI |

### Le tableau de bord seul

`streamlit run outil/dashboard/app.py -- --results resultats/dernier` : verdict et indicateurs ; comparaison par
endpoint ; distribution (courbe des percentiles) ; évolution dans le temps ; rapport de l'IA ;
évaluation (précision/rappel des régressions et des goulots, chiffres, coût) ; **validation par les
étudiants** : chaque conclusion de l'IA est acceptée ou rejetée, avec un commentaire et la décision
finale de livraison, enregistrées dans `validation_humaine.json`. Bascule sur le test A/A
dans la barre latérale ; versions comparées (dossiers ou commits) affichées.

## 11. Résultats obtenus

Modèle `openai/gpt-oss-120b` (Groq), température 0, Windows, application et outil de mesure
sur le même PC. Mesures avec JMeter 5.6.3 (60 s par version, 10 utilisateurs, une exécution par
configuration ; résultats dans `resultats/shopapi/` et `resultats/bibliotheque/`). L'historique des
mesures pendant la mise au point du prompt est dans le journal de prompts.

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

**Intégration continue** (ShopAPI, commit contre commit précédent) : un commit ajoutant 40 ms sur
`/users/{id}` est détecté seul (+40 ms mesurés), pipeline rouge ; après le `git revert`, la règle dit
OK mais l'IA signale `/orders` (+1 ms, bruit du serveur GitHub) : fausse alerte, d'où la validation humaine.

**Bakery Demo** (vraie application, 4 commits) : mesures à ajouter.

Limites : ShopAPI et Bibliothèque créées pour le projet ; Bakery Demo est une vraie application mais
ses régressions ont été écrites par nous ; une seule machine, peu d'exécutions par configuration ;
sévérités attendues fixées avant les mesures.

## 12. Arborescence

```
outil/
├── mesurer.py                 phase 1 : mesurer une version avec JMeter (-> .jtl)
├── perf_ia.py                 phase 2 : compare (analyse de deux .jtl) ; dossiers / commits (CI)
├── run_pipeline.py            démo : projets-test/<app> v1 contre v2 avec A/A
├── env_local.py               lecture du fichier .env (clé de l'IA, JMeter)
├── requirements.txt
├── jmeter/jmeter.py           lancement d'Apache JMeter (plan .jmx -> .jtl + rapport HTML)
├── analysis/analyze.py        statistiques + règle sans IA (régressions et goulots)
├── ai/agent.py                analyste + rédacteur, validation JSON, garde-fou, trace
├── prompts/                   analyste.md, redacteur.md + journal de prompts
├── evaluation/evaluate.py     précision, rappel, chiffres, sévérité, coût
├── evaluation/ground_truth_aa.json   vérité terrain du test A/A
├── dashboard/app.py           tableau de bord Streamlit (résultats + validation)
├── demo/                      interface de démonstration (streamlit run outil/demo/app.py)
└── tools/compare_versions.py  démarrage des versions + JMeter + analyse (dossiers / commits)
projets-test/                  systèmes sous test (code, plan JMeter, configuration)
resultats/                     dernier/ (dernier lancement, non versionné) + un dossier par expérience
.github/workflows/             CI : perf-commits.yml (chaque push), performance.yml (évaluation)
```
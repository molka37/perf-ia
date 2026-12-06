"""
Analyse DÉTERMINISTE de deux fichiers JTL (référence vs candidate) avec pandas.

Rôle dans le pipeline : c'est Python qui CALCULE les chiffres (percentiles,
débit, erreurs, tests statistiques). L'IA ne fait que les INTERPRÉTER.
Un LLM est mauvais en calcul sur des centaines de milliers de lignes ; on ne
lui donne donc jamais le JTL brut, seulement ce résumé.

Sorties :
  - summary.json   : résumé agrégé -> entrée de l'agent IA
  - baseline.json  : détection par simple règle statistique (sans IA) des régressions
                     ET des goulots d'étranglement, qui sert de POINT DE COMPARAISON
                     pour évaluer l'IA (et de garde-fou pour les régressions)

Exemple :
  python outil/analysis/analyze.py --baseline resultats/dernier/v1.jtl --candidate resultats/dernier/v2.jtl \
         --out resultats/dernier/summary.json --rules-out resultats/dernier/baseline.json
"""
import argparse
from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats

PCTS = [50, 90, 95, 99]

# Seuils de la règle statistique (détecteur "classique" sans IA)
SEUILS = {
    "alpha": 0.01,                 # significativité statistique
    "latence_p95_pct": 10.0,       # +10 % sur le p95 ...
    "latence_p99_pct": 25.0,       # ... ou +25 % sur le p99
    "latence_min_ms": 5.0,         # et au moins +5 ms (on ignore les micro-écarts)
    # Taille d'effet (delta de Cliff, sans unité, de -1 à 1) exigée quand c'est Mann-Whitney qui
    # détecte l'écart : avec des centaines de requêtes, Mann-Whitney devient « significatif » pour
    # des écarts minuscules dus à la machine. 0,33 = effet « moyen » (Romano et al., 2006).
    # Ne s'applique pas au test de queue (une régression de queue a, par nature, un petit delta).
    "effet_min_cliff": 0.33,
    "min_requetes": 30,            # en dessous, percentiles peu fiables : pas de conclusion
    "erreurs_min_points": 0.5,     # +0.5 point de taux d'erreur
    # Goulots d'étranglement (dans la nouvelle version) : un endpoint est un goulot s'il
    "goulot_part_facteur": 1.5,    # consomme >= 1,5 x sa part « équitable » du temps total (100 % / nb endpoints)
    "goulot_p95_facteur": 2.0,     # ou a un p95 >= 2 x le p95 médian des endpoints (et +5 ms au moins)
    "goulot_erreurs_pct": 1.0,     # ou échoue sur au moins 1 % des requêtes
}


def load_jtl(path: str, warmup_s: float) -> pd.DataFrame:
    df = pd.read_csv(path, usecols=["timeStamp", "elapsed", "label", "responseCode",
                                    "success"])
    df["success"] = df["success"].astype(str).str.lower() == "true"
    t0 = df["timeStamp"].min()
    df["t_s"] = (df["timeStamp"] - t0) / 1000
    return df[df["t_s"] >= warmup_s].copy()   # on retire la phase de chauffe


def describe(df: pd.DataFrame) -> dict:
    duration = max((df["timeStamp"].max() - df["timeStamp"].min()) / 1000, 1e-9)
    ok = df.loc[df["success"], "elapsed"]
    base = ok if len(ok) else df["elapsed"]
    d = {
        "requetes": int(len(df)),
        "moyenne_ms": round(float(base.mean()), 1),
        **{f"p{p}_ms": round(float(np.percentile(base, p)), 1) for p in PCTS},
        "max_ms": int(base.max()),
        "temps_cumule_ms": int(df["elapsed"].sum()),
        "debit_rps": round(len(df) / duration, 2),
        "taux_erreur_pct": round(100 * (1 - df["success"].mean()), 2),
        "erreurs": int((~df["success"]).sum()),
    }
    codes = df.loc[~df["success"], "responseCode"].astype(str).value_counts()
    d["codes_erreur"] = {k: int(v) for k, v in codes.items()}
    return d


def pct(a, b):
    return round(100 * (b - a) / a, 1) if a else None


def cliffs_delta(x, y, max_n=3000, seed=0):
    """Taille d'effet de Cliff (−1..1) : >0 signifie y (v2) plutôt plus lent que x (v1)."""
    rng = np.random.default_rng(seed)
    x = rng.choice(x, min(len(x), max_n), replace=False)
    y = rng.choice(y, min(len(y), max_n), replace=False)
    u = stats.mannwhitneyu(y, x, alternative="two-sided").statistic
    return round(float(2 * u / (len(x) * len(y)) - 1), 3)


def compare(df1, df2, label):
    a, b = describe(df1), describe(df2)
    x = df1.loc[df1["success"], "elapsed"].to_numpy()
    y = df2.loc[df2["success"], "elapsed"].to_numpy()
    mw_p = float(stats.mannwhitneyu(y, x, alternative="greater").pvalue) if len(x) and len(y) else 1.0
    # Test de QUEUE : la proportion de requêtes plus lentes que le p99 de la v1 a-t-elle
    # vraiment augmenté ? (robuste : 1 ou 2 requêtes lentes isolées ne suffisent pas)
    thr = a["p99_ms"]
    slow1 = int((x > thr).sum()) if len(x) else 0
    slow2 = int((y > thr).sum()) if len(y) else 0
    tail_p = float(stats.fisher_exact([[slow2, len(y) - slow2], [slow1, len(x) - slow1]],
                                      alternative="greater").pvalue) if len(x) and len(y) else 1.0
    table = [[a["erreurs"], a["requetes"] - a["erreurs"]],
             [b["erreurs"], b["requetes"] - b["erreurs"]]]
    fisher_p = float(stats.fisher_exact(table, alternative="less").pvalue)
    return {
        "endpoint": label,
        "v1": a,
        "v2": b,
        "variation_pct": {
            "moyenne": pct(a["moyenne_ms"], b["moyenne_ms"]),
            **{f"p{p}": pct(a[f"p{p}_ms"], b[f"p{p}_ms"]) for p in PCTS},
            "debit": pct(a["debit_rps"], b["debit_rps"]),
        },
        "variation_erreurs_points": round(b["taux_erreur_pct"] - a["taux_erreur_pct"], 2),
        "tests_statistiques": {
            "mann_whitney_p_value": float(f"{mw_p:.3g}"),
            "cliffs_delta": cliffs_delta(x, y) if len(x) and len(y) else 0.0,
            "fisher_erreurs_p_value": float(f"{fisher_p:.3g}"),
            "queue_seuil_ms": thr,
            "queue_lentes_v1": slow1,
            "queue_lentes_v2": slow2,
            "queue_fisher_p_value": float(f"{tail_p:.3g}"),
        },
    }


def rule_based_detection(endpoints):
    """Détecteur classique sans IA : seuils fixes + tests statistiques.
    Correction de Bonferroni : on teste plusieurs endpoints à la fois, donc le seuil de
    significativité est divisé par leur nombre (sinon, de fausses alertes apparaissent par hasard)."""
    alpha = SEUILS["alpha"] / max(len(endpoints), 1)
    found = []
    for e in endpoints:
        v, t = e["variation_pct"], e["tests_statistiques"]
        diff95 = e["v2"]["p95_ms"] - e["v1"]["p95_ms"]
        diff99 = e["v2"]["p99_ms"] - e["v1"]["p99_ms"]
        diff50 = e["v2"]["p50_ms"] - e["v1"]["p50_ms"]
        # Ralentissement de la MAJORITÉ des requêtes (médiane), même si le p95 bouge peu :
        # exige Mann-Whitney ET une taille d'effet suffisante (sinon c'est le bruit de la machine)
        mediane = (t["mann_whitney_p_value"] < alpha and t["cliffs_delta"] >= SEUILS["effet_min_cliff"]
                   and (v["p50"] or 0) >= SEUILS["latence_p95_pct"] and diff50 >= SEUILS["latence_min_ms"])
        # Significatif si toute la distribution glisse NETTEMENT (Mann-Whitney + taille d'effet)
        # OU si la part de requêtes lentes augmente vraiment (test de queue) ; un p99 isolé ne suffit plus.
        # Avec trop peu de requêtes, les percentiles ne sont pas fiables : pas de conclusion sur la
        # latence (le test exact de Fisher sur les erreurs, lui, reste valable)
        lat = not e.get("echantillon_insuffisant") and (
            (t["mann_whitney_p_value"] < alpha and t["cliffs_delta"] >= SEUILS["effet_min_cliff"])
            or t.get("queue_fisher_p_value", 1.0) < alpha)
        if lat and (((v["p95"] or 0) >= SEUILS["latence_p95_pct"] and diff95 >= SEUILS["latence_min_ms"])
                    or ((v["p99"] or 0) >= SEUILS["latence_p99_pct"] and diff99 >= SEUILS["latence_min_ms"])
                    or mediane):
            worst = max(v["p95"] or 0, v["p99"] or 0, (v["p50"] or 0) if mediane else 0)
            found.append({"endpoint": e["endpoint"], "type": "latence",
                          "severite": "critique" if worst >= 100 else "majeure" if worst >= 25 else "mineure"})
        if (t["fisher_erreurs_p_value"] < alpha
                and e["variation_erreurs_points"] >= SEUILS["erreurs_min_points"]):
            found.append({"endpoint": e["endpoint"], "type": "erreurs",
                          "severite": "critique" if e["variation_erreurs_points"] >= 5 else "majeure"})
    return {"detecteur": "règle statistique (sans IA)", "seuils": SEUILS, "alpha_corrige": alpha,
            "regressions": found, "verdict": "REGRESSION" if found else "OK"}


def add_time_share(endpoints):
    """Part du temps total de réponse consommée par chaque endpoint (en %), pour v1 et v2.
    Un endpoint à la fois fréquent et lent « consomme » le serveur : c'est un goulot typique."""
    for ver in ("v1", "v2"):
        total = sum(e[ver]["temps_cumule_ms"] for e in endpoints) or 1
        for e in endpoints:
            e[ver]["part_temps_pct"] = round(100 * e[ver]["temps_cumule_ms"] / total, 1)


def rule_based_bottlenecks(endpoints, version="v2"):
    """Goulots d'étranglement de référence (sans IA) dans une version : endpoints qui consomment une
    part disproportionnée du temps total, nettement plus lents que les autres, ou qui échouent souvent."""
    if not endpoints:
        return []
    n = len(endpoints)
    part_min = SEUILS["goulot_part_facteur"] * 100 / n
    p95_med = float(np.median([e[version]["p95_ms"] for e in endpoints]))
    found = []
    for e in endpoints:
        if e.get("echantillon_insuffisant"):
            continue                    # p95 calculé sur trop peu de requêtes : pas de conclusion
        m = e[version]
        raisons = []
        if m["part_temps_pct"] >= part_min:
            raisons.append(f"consomme {m['part_temps_pct']} % du temps total (seuil {part_min:.1f} %)")
        if m["p95_ms"] >= SEUILS["goulot_p95_facteur"] * p95_med and m["p95_ms"] - p95_med >= SEUILS["latence_min_ms"]:
            raisons.append(f"p95 {m['p95_ms']} ms, >= {SEUILS['goulot_p95_facteur']:g} x le p95 médian ({p95_med:g} ms)")
        if m["taux_erreur_pct"] >= SEUILS["goulot_erreurs_pct"]:
            raisons.append(f"{m['taux_erreur_pct']} % d'erreurs")
        if raisons:
            found.append({"endpoint": e["endpoint"], "raisons": raisons,
                          "part_temps_pct": m["part_temps_pct"], "p95_ms": m["p95_ms"],
                          "taux_erreur_pct": m["taux_erreur_pct"]})
    return sorted(found, key=lambda g: -g["part_temps_pct"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", required=True, help="JTL de la version de référence (v1)")
    p.add_argument("--candidate", required=True, help="JTL de la nouvelle version (v2)")
    p.add_argument("--out", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "summary.json"))
    p.add_argument("--rules-out", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "baseline.json"))
    p.add_argument("--warmup", type=float, default=5, help="secondes de chauffe ignorées")
    args = p.parse_args()

    d1, d2 = load_jtl(args.baseline, args.warmup), load_jtl(args.candidate, args.warmup)
    l1, l2 = set(d1["label"]), set(d2["label"])
    endpoints = [compare(d1[d1.label == l], d2[d2.label == l], l) for l in sorted(l1 & l2)]
    for e in endpoints:                 # trop peu de requêtes : chiffres affichés, mais pas de conclusion
        e["echantillon_insuffisant"] = min(e["v1"]["requetes"], e["v2"]["requetes"]) < SEUILS["min_requetes"]
    # Endpoints mesurés dans une seule version : impossible à comparer, mais on le signale
    # (un endpoint qui disparaît ou apparaît peut révéler un changement du code ou du plan de test)
    absents = {"seulement_v1": sorted(l1 - l2), "seulement_v2": sorted(l2 - l1)}
    add_time_share(endpoints)
    g1, g2 = describe(d1), describe(d2)
    summary = {
        "meta": {"fichier_v1": args.baseline, "fichier_v2": args.candidate,
                 "chauffe_ignoree_s": args.warmup,
                 "unite": "millisecondes ; variations en % de v1 vers v2"},
        "global": {"v1": g1, "v2": g2,
                   "variation_pct": {"p95": pct(g1["p95_ms"], g2["p95_ms"]),
                                     "debit": pct(g1["debit_rps"], g2["debit_rps"])},
                   "variation_erreurs_points": round(g2["taux_erreur_pct"] - g1["taux_erreur_pct"], 2)},
        "endpoints": endpoints,
        "endpoints_non_compares": absents,
        "seuil_significativite": {
            "alpha": SEUILS["alpha"],
            "alpha_corrige_bonferroni": float(f"{SEUILS['alpha'] / max(len(endpoints), 1):.3g}"),
            # même écart minimal que la règle sans IA : l'IA et la règle jugent avec le même seuil
            "ecart_min_latence_ms": SEUILS["latence_min_ms"],
            "effet_min_cliff": SEUILS["effet_min_cliff"],
            "min_requetes": SEUILS["min_requetes"],
            "explication": "un test n'est significatif que si sa p-value est inférieure à "
                           "alpha_corrige (correction des comparaisons multiples)"},
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    rules = rule_based_detection(endpoints)
    rules["goulots"] = rule_based_bottlenecks(endpoints, "v2")
    with open(args.rules_out, "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False, indent=2)

    print(f"{'Endpoint':24} {'p95 v1':>8} {'p95 v2':>8} {'Δp95%':>7} {'Δp99%':>7} "
          f"{'err v2%':>7} {'p MW':>9} {'delta':>6} {'lentes v1/v2':>12} {'p queue':>9}")
    for e in endpoints:
        print(f"{e['endpoint']:24} {e['v1']['p95_ms']:8.1f} {e['v2']['p95_ms']:8.1f} "
              f"{e['variation_pct']['p95'] or 0:7.1f} {e['variation_pct']['p99'] or 0:7.1f} "
              f"{e['v2']['taux_erreur_pct']:7.2f} {e['tests_statistiques']['mann_whitney_p_value']:9.2g} "
              f"{e['tests_statistiques']['cliffs_delta']:6.2f} "
              f"{str(e['tests_statistiques']['queue_lentes_v1']) + '/' + str(e['tests_statistiques']['queue_lentes_v2']):>12} "
              f"{e['tests_statistiques']['queue_fisher_p_value']:9.2g}"
              + ("   (échantillon insuffisant)" if e["echantillon_insuffisant"] else ""))
    for cle, txt in (("seulement_v1", "mesurés seulement en v1"), ("seulement_v2", "mesurés seulement en v2")):
        if absents[cle]:
            print(f"Endpoints {txt} (non comparés) : " + ", ".join(absents[cle]))
    print(f"\nDétecteur sans IA : {rules['verdict']} -> "
          + ", ".join(f"{r['endpoint']} ({r['type']})" for r in rules["regressions"]))
    print("Goulots de la nouvelle version (sans IA) : "
          + (", ".join(g["endpoint"] for g in rules["goulots"]) or "aucun"))


if __name__ == "__main__":
    main()

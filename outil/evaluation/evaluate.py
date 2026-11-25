"""
ÉVALUATION de l'IA (la partie la plus importante du projet, 25 % de la note).

On compare le diagnostic de l'IA :
  - à la VÉRITÉ TERRAIN (régressions injectées volontairement, projets-test/<app>/ground_truth.json) ;
  - au DÉTECTEUR SANS IA (règle statistique, baseline.json) ;
  - aux CHIFFRES RÉELS (summary.json) pour repérer les hallucinations.

Métriques produites :
  - précision, rappel, F1 (IA et détecteur sans IA)
  - précision, rappel, F1 des GOULOTS D'ÉTRANGLEMENT cités par l'IA, comparés aux goulots
    de référence calculés sans IA (baseline.json, règle documentée dans analyze.py)
  - exactitude de la sévérité
  - taux de chiffres hallucinés (dans le JSON et dans le rapport Markdown)
  - coût : tokens, durée, nombre de tentatives

Pour un test A/A (v1 contre v1), utilisez --ground-truth evaluation/ground_truth_aa.json :
toute régression signalée est alors un faux positif.
"""
import argparse
import json
import re
from pathlib import Path


def key(endpoint, typ):
    return (endpoint.strip().lower(), typ.strip().lower())


def scores(predicted: list, truth: list) -> dict:
    pred = {key(r["endpoint"], r["type"]) for r in predicted}
    real = {key(r["endpoint"], r["type"]) for r in truth}
    tp, fp, fn = pred & real, pred - real, real - pred
    precision = len(tp) / len(pred) if pred else (1.0 if not real else 0.0)
    recall = len(tp) / len(real) if real else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"vrais_positifs": sorted(" | ".join(k) for k in tp),
            "faux_positifs": sorted(" | ".join(k) for k in fp),
            "faux_negatifs": sorted(" | ".join(k) for k in fn),
            "precision": round(precision, 3), "rappel": round(recall, 3), "f1": round(f1, 3)}


def bottleneck_scores(ai_goulots: list, ref_goulots: list) -> dict:
    """Goulots cités par l'IA comparés aux goulots de référence calculés sans IA (analyze.py)."""
    pred = {str(g.get("endpoint", "")).strip().lower() for g in ai_goulots}
    real = {g["endpoint"].strip().lower() for g in ref_goulots}
    tp, fp, fn = pred & real, pred - real, real - pred
    precision = len(tp) / len(pred) if pred else (1.0 if not real else 0.0)
    recall = len(tp) / len(real) if real else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"reference": [g["endpoint"] for g in ref_goulots],
            "ia": [g.get("endpoint") for g in ai_goulots],
            "vrais_positifs": sorted(tp), "faux_positifs": sorted(fp), "faux_negatifs": sorted(fn),
            "precision": round(precision, 3), "rappel": round(recall, 3), "f1": round(f1, 3)}


def close(a, b, rel=0.02, abs_tol=0.6):
    return a is not None and b is not None and (abs(a - b) <= abs_tol or abs(a - b) <= rel * abs(b))


def check_numbers(analysis: dict, summary: dict) -> list:
    """Vérifie que chaque chiffre cité par l'IA existe vraiment dans le résumé."""
    by_ep = {e["endpoint"]: e for e in summary["endpoints"]}
    checks = []
    for r in analysis.get("regressions", []):
        e, m = by_ep.get(r.get("endpoint")), r.get("metrique")
        if e is None or m not in e["v1"]:
            checks.append({"endpoint": r.get("endpoint"), "metrique": m, "champ": "endpoint/metrique",
                           "valeur_ia": None, "valeur_reelle": None, "correct": False})
            continue
        real_var = (e["variation_erreurs_points"] if m == "taux_erreur_pct"
                    else e["variation_pct"].get(m.replace("_ms", "")))
        for champ, ia, real in [("valeur_v1", r.get("valeur_v1"), e["v1"][m]),
                                ("valeur_v2", r.get("valeur_v2"), e["v2"][m]),
                                ("variation_pct", r.get("variation_pct"), real_var)]:
            checks.append({"endpoint": r["endpoint"], "metrique": m, "champ": champ,
                           "valeur_ia": ia, "valeur_reelle": real, "correct": close(ia, real)})
    for g in analysis.get("goulots", []):
        e, m = by_ep.get(g.get("endpoint")), g.get("metrique")
        if e is None or m not in e["v2"] or not isinstance(g.get("valeur"), (int, float)):
            continue   # goulot sans chiffre vérifiable : jugé par la validation humaine
        checks.append({"endpoint": g["endpoint"], "metrique": m, "champ": "goulot.valeur",
                       "valeur_ia": g["valeur"], "valeur_reelle": e["v2"][m],
                       "correct": close(g["valeur"], e["v2"][m])})
    return checks


def collect(obj, unit, parent="", acc=None):
    """Valeurs du résumé utilisables avec une unité : 'ms' (champs *_ms) ou '%' (variations, taux)."""
    acc = set() if acc is None else acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            collect(v, unit, k if not isinstance(v, (int, float)) else parent + "/" + k, acc)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                name = (parent + "/" + k).lower()
                if unit == "ms" and k.endswith("_ms"):
                    acc.add(float(v))
                if unit == "%" and ("variation" in name or "taux" in name or "pct" in name):
                    acc.add(float(v))
    elif isinstance(obj, list):
        for v in obj:
            collect(v, unit, parent, acc)
    return acc


# Seuils écrits dans les prompts : les citer n'est pas une hallucination
SEUILS_PROMPT = {"ms": {5.0, 10.0}, "%": {0.5, 5.0, 10.0, 25.0, 100.0}}


def derived(summary: dict) -> dict:
    """Valeurs qu'on peut CALCULER à partir des mesures (écart en ms, variation en %)."""
    out = {"ms": set(), "%": set()}
    blocks = [summary.get("global", {})] + summary.get("endpoints", [])
    for b in blocks:
        v1, v2 = b.get("v1", {}), b.get("v2", {})
        for k, a in v1.items():
            c = v2.get(k)
            if not isinstance(a, (int, float)) or not isinstance(c, (int, float)):
                continue
            if k.endswith("_ms"):
                out["ms"].add(round(c - a, 2))
            if a:
                out["%"].add(round(100 * (c - a) / a, 2))
            if k == "taux_erreur_pct":
                out["%"].add(round(c - a, 2))
    return out


def check_report(md: str, summary: dict) -> dict:
    """Classe chaque nombre suivi de 'ms' ou '%' dans le rapport :
    - présent dans le résumé calculé par pandas,
    - seuil cité depuis le prompt,
    - CALCULÉ par l'IA mais exact (consigne non respectée, sans erreur),
    - INTROUVABLE (hallucination)."""
    known = {"ms": collect(summary, "ms"), "%": collect(summary, "%")}
    calc = derived(summary)
    found = re.findall(r"([+\-−]?\d+(?:[.,]\d+)?)\s*(ms|%)", md)
    unknown, computed, thresholds = [], [], []
    for txt, unit in found:
        v = abs(float(txt.replace(",", ".").replace("−", "-")))
        label = f"{txt} {unit}"
        if any(close(v, abs(k), rel=0.01, abs_tol=0.11) for k in known[unit]):
            continue
        if any(close(v, k, rel=0.001, abs_tol=0.01) for k in SEUILS_PROMPT[unit]):
            thresholds.append(label)
        elif any(close(v, abs(k), rel=0.02, abs_tol=0.15) for k in calc[unit]):
            computed.append(label)
        else:
            unknown.append(label)
    return {"nombres_verifies": len(found), "nombres_introuvables": unknown,
            "nombres_calcules_exacts": computed, "seuils_cites": thresholds,
            "taux_hallucination": round(len(unknown) / len(found), 3) if found else 0.0}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ground-truth", default=str(Path(__file__).resolve().parent.parent.parent / "projets-test" / "shopapi" / "ground_truth.json"))
    p.add_argument("--summary", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "summary.json"))
    p.add_argument("--ai", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "ai_analysis.json"))
    p.add_argument("--report", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "rapport_ia.md"))
    p.add_argument("--baseline", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "baseline.json"))
    p.add_argument("--trace", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "ai_trace.json"))
    p.add_argument("--out", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "evaluation.json"))
    a = p.parse_args()

    truth = json.loads(Path(a.ground_truth).read_text(encoding="utf-8"))
    summary = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    baseline = json.loads(Path(a.baseline).read_text(encoding="utf-8"))
    result = {"verite_terrain": truth["regressions"],
              "sans_ia": scores(baseline["regressions"], truth["regressions"])}

    if Path(a.ai).exists():
        ai = json.loads(Path(a.ai).read_text(encoding="utf-8"))
        result["ia"] = scores(ai["regressions"], truth["regressions"])
        own = [r for r in ai["regressions"] if r.get("source") != "garde-fou"]
        if len(own) != len(ai["regressions"]):
            # Score de l'IA SEULE (sans les ajouts du garde-fou), pour rester honnête
            result["ia_seule"] = scores(own, truth["regressions"])
            result["ajouts_garde_fou"] = [r["endpoint"] for r in ai["regressions"]
                                          if r.get("source") == "garde-fou"]
        sev_truth = {key(r["endpoint"], r["type"]): r["severite_attendue"] for r in truth["regressions"]}
        sev = [{"endpoint": r["endpoint"], "type": r["type"], "ia": r["severite"],
                "attendue": sev_truth[key(r["endpoint"], r["type"])],
                "correct": r["severite"] == sev_truth[key(r["endpoint"], r["type"])]}
               for r in ai["regressions"] if key(r["endpoint"], r["type"]) in sev_truth]
        result["severite"] = {"details": sev, "exactitude": round(
            sum(s["correct"] for s in sev) / len(sev), 3) if sev else None}
        if "goulots" in baseline:
            result["goulots"] = bottleneck_scores(ai.get("goulots", []), baseline["goulots"])
        checks = check_numbers(ai, summary)
        result["chiffres_json"] = {"details": checks, "taux_corrects": round(
            sum(c["correct"] for c in checks) / len(checks), 3) if checks else None}
        # Causes : comparaison à faire À LA MAIN (validation humaine demandée par le sujet)
        causes_reelles = {key(r["endpoint"], r["type"]): r["cause"] for r in truth["regressions"]}
        result["causes_a_valider"] = [
            {"endpoint": r["endpoint"], "type": r["type"], "cause_ia": r.get("cause_probable"),
             "cause_reelle": causes_reelles.get(key(r["endpoint"], r["type"]), "(pas une vraie régression)"),
             "valide_par_etudiant": None}
            for r in ai["regressions"]]
        if Path(a.report).exists():
            result["rapport_markdown"] = check_report(Path(a.report).read_text(encoding="utf-8"),
                                                      summary)
        if Path(a.trace).exists():
            t = json.loads(Path(a.trace).read_text(encoding="utf-8"))
            result["cout"] = {**t.get("total", {}), "modele": ai.get("_meta", {}).get("modele"),
                              "tentatives_analyste": ai.get("_meta", {}).get("tentatives")}

    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== Évaluation ===")
    for name in ("sans_ia", "ia", "ia_seule"):
        if name in result:
            s = result[name]
            print(f"{name:9} précision={s['precision']:.2f} rappel={s['rappel']:.2f} f1={s['f1']:.2f} "
                  f"| FP={s['faux_positifs']} FN={s['faux_negatifs']}")
    if result.get("ajouts_garde_fou"):
        print(f"(ia = IA + garde-fou ; ajouts du garde-fou : {result['ajouts_garde_fou']})")
    if "goulots" in result:
        g = result["goulots"]
        print(f"goulots  précision={g['precision']:.2f} rappel={g['rappel']:.2f} f1={g['f1']:.2f} "
              f"| référence={g['reference']} IA={g['ia']}")
    if "chiffres_json" in result:
        print(f"Chiffres corrects dans le JSON IA : {result['chiffres_json']['taux_corrects']}")
    if "rapport_markdown" in result:
        rm = result["rapport_markdown"]
        print(f"Rapport : {rm['nombres_verifies']} nombres vérifiés")
        print(f"  introuvables (hallucinations)        : {rm['nombres_introuvables']}")
        print(f"  calculés par l'IA mais exacts        : {rm['nombres_calcules_exacts']}")
        print(f"  seuils cités depuis le prompt        : {rm['seuils_cites']}")
    if "ia" not in result:
        print("(Pas encore d'analyse IA : lancez ai/agent.py)")


if __name__ == "__main__":
    main()

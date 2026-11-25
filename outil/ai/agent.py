"""
Agent IA en DEUX étapes (deux rôles) :

  1. ANALYSTE  : lit summary.json -> diagnostic JSON structuré (régressions, goulots...)
                 La sortie est VALIDÉE ; en cas de JSON invalide, l'erreur est renvoyée
                 au modèle (jusqu'à 2 nouvelles tentatives).
  2. RÉDACTEUR : transforme le diagnostic en rapport Markdown lisible.

Fournisseurs supportés (variable LLM_PROVIDER) :
  - anthropic : API Claude                       (LLM_API_KEY obligatoire)
  - openai    : toute API compatible OpenAI      (OpenAI, Groq, Google Gemini, Mistral, OpenRouter...)
                -> LLM_BASE_URL, LLM_API_KEY
  Variables facultatives : LLM_MAX_TOKENS (longueur max. de la réponse, 4096 par défaut),
                           LLM_REASONING_EFFORT (low / medium / high, modèles qui raisonnent)
  - ollama    : modèle LOCAL gratuit via Ollama  (aucune clé ; LLM_BASE_URL=http://localhost:11434)
                -> LLM_NUM_CTX : taille de la fenêtre de contexte (8192 par défaut)

Exemples :
  LLM_PROVIDER=ollama LLM_MODEL=qwen2.5:3b python outil/ai/agent.py
  LLM_PROVIDER=openai LLM_BASE_URL=https://api.groq.com/openai/v1 \
      LLM_API_KEY=gsk_... LLM_MODEL=openai/gpt-oss-120b python outil/ai/agent.py

Toutes les entrées/sorties (prompts, réponses brutes, tokens, durées) sont enregistrées
dans resultats/<dossier>/ai_trace.json : c'est la base de votre JOURNAL DE PROMPTS.
"""
import argparse
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import requests
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
from analyze import rule_based_detection  # noqa: E402  (détecteur statistique, sert de garde-fou)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env_local import charger_env  # noqa: E402
charger_env()

try:
    # Utilise les certificats de Windows/macOS au lieu de ceux de Python.
    # Indispensable derrière un antivirus ou un réseau (université, entreprise) qui
    # inspecte le HTTPS : sinon erreur « CERTIFICATE_VERIFY_FAILED ... self signed certificate ».
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_METRICS = {"p50_ms", "p90_ms", "p95_ms", "p99_ms", "moyenne_ms", "taux_erreur_pct"}
ALLOWED_SEV = {"critique", "majeure", "mineure"}
_LIMITS: dict = {}   # limites apprises pendant l'exécution (ex. longueur de réponse acceptée)


# --------------------------------------------------------------------------- #
# Appel au modèle
# --------------------------------------------------------------------------- #
def call_llm(system: str, user: str, temperature: float, json_mode: bool = False) -> dict:
    provider = os.getenv("LLM_PROVIDER", "ollama").lower()
    model = os.getenv("LLM_MODEL", "qwen2.5:7b")
    key = os.getenv("LLM_API_KEY", "")
    t0 = time.time()
    if provider == "anthropic":
        r = requests.post(
            os.getenv("LLM_BASE_URL", "https://api.anthropic.com") + "/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": model, "max_tokens": 4000, "temperature": temperature,
                  "system": system, "messages": [{"role": "user", "content": user}]},
            timeout=300)
        r.raise_for_status()
        data = r.json()
        text = "".join(b.get("text", "") for b in data["content"])
        usage = {"entree": data["usage"]["input_tokens"], "sortie": data["usage"]["output_tokens"]}
        fin = data.get("stop_reason")
    elif provider == "ollama":
        # API native d'Ollama : elle permet d'agrandir la fenêtre de contexte (num_ctx).
        # Par défaut Ollama coupe SANS PRÉVENIR les messages trop longs (2048 ou 4096 tokens).
        base = os.getenv("LLM_BASE_URL", "http://localhost:11434").rstrip("/")
        base = base[:-3] if base.endswith("/v1") else base
        body = {"model": model, "stream": False,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "options": {"temperature": temperature,
                            "num_ctx": int(os.getenv("LLM_NUM_CTX", "8192"))}}
        if json_mode:
            body["format"] = "json"   # force une réponse JSON valide
        r = requests.post(base + "/api/chat", json=body, timeout=900)
        r.raise_for_status()
        data = r.json()
        text = data["message"]["content"]
        usage = {"entree": data.get("prompt_eval_count"), "sortie": data.get("eval_count")}
        fin = data.get("done_reason")
    else:  # openai : tout serveur compatible OpenAI (OpenAI, Groq, Gemini, Mistral...)
        base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        body = {"model": model, "temperature": temperature,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}   # force une réponse JSON
        # Longueur maximale de la réponse. Certains fournisseurs (Groq : 1024 par défaut) coupent
        # sinon les réponses longues, surtout avec les modèles qui « raisonnent » avant de répondre.
        body["max_tokens"] = _LIMITS.get("max_tokens") or int(os.getenv("LLM_MAX_TOKENS", "4096"))
        if os.getenv("LLM_REASONING_EFFORT"):        # facultatif : low / medium / high (gpt-oss...)
            body["reasoning_effort"] = os.getenv("LLM_REASONING_EFFORT")
        url = base.rstrip("/") + "/chat/completions"
        attente = 0.0
        optional = ["reasoning_effort", "response_format"]   # retirés si le serveur les refuse
        for essai in range(8):
            r = requests.post(url, headers=headers, timeout=600, json=body)
            if r.status_code == 413:
                # Requête trop grosse pour la limite par minute (message + réponse maximale) :
                # on réduit la longueur de réponse demandée pour tenir dans la limite.
                m = re.search(r"Limit (\d+), Requested (\d+)", r.text)
                if m and body.get("max_tokens", 0) > 1200:
                    exces = int(m.group(2)) - int(m.group(1))
                    body["max_tokens"] = max(1000, body["max_tokens"] - exces - 100)
                    _LIMITS["max_tokens"] = body["max_tokens"]   # retenu pour les appels suivants
                    print(f"   requête trop grosse pour la limite par minute : réponse limitée à "
                          f"{body['max_tokens']} tokens, nouvel essai")
                    continue
            if r.status_code == 400:
                drop = next((k for k in optional if k in body), None)
                if drop:
                    print(f"   le serveur refuse le paramètre '{drop}' : nouvel essai sans lui")
                    body.pop(drop)
                    continue
            if r.status_code != 429:
                break
            # 429 = limite de débit (offre gratuite) : on attend le délai demandé puis on réessaie
            m = re.search(r"try again in ([\d.]+)(ms|s)", r.text)
            wait = float(r.headers.get("retry-after") or 0) or (
                float(m.group(1)) / (1000 if m.group(2) == "ms" else 1) if m else 15)
            wait = min(wait + 1, 65)
            print(f"   limite de débit atteinte : attente de {wait:.0f} s puis nouvel essai...")
            time.sleep(wait)
            attente += wait
        if not r.ok:
            raise SystemExit(f"Erreur de l'API ({r.status_code}) : {r.text[:500]}")
        data = r.json()
        text = data["choices"][0]["message"]["content"] or ""
        fin = data["choices"][0].get("finish_reason")
        u = data.get("usage") or {}
        usage = {"entree": u.get("prompt_tokens"), "sortie": u.get("completion_tokens")}
    attente = locals().get("attente", 0.0)
    if fin in ("length", "max_tokens"):
        print("   attention : réponse COUPÉE par le modèle (limite de longueur atteinte)")
    return {"texte": text, "tokens": usage, "duree_s": round(time.time() - t0 - attente, 2),
            "raison_arret": fin,
            "attente_limite_s": round(attente, 1),
            "fournisseur": provider, "modele": model}


# --------------------------------------------------------------------------- #
# Validation de la sortie structurée
# --------------------------------------------------------------------------- #
def extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("aucun objet JSON trouvé dans la réponse")
    return json.loads(text[start:end + 1])


def validate(analysis: dict, endpoints: set) -> list[str]:
    errors = []
    if analysis.get("verdict") not in {"REGRESSION", "OK", "INCONCLUSIF"}:
        errors.append("'verdict' doit valoir REGRESSION, OK ou INCONCLUSIF")
    if not isinstance(analysis.get("regressions"), list):
        errors.append("'regressions' doit être une liste")
        return errors
    for i, r in enumerate(analysis["regressions"]):
        if r.get("endpoint") not in endpoints:
            errors.append(f"regressions[{i}].endpoint '{r.get('endpoint')}' n'existe pas dans le JSON")
        if r.get("type") not in {"latence", "erreurs"}:
            errors.append(f"regressions[{i}].type invalide")
        if r.get("metrique") not in ALLOWED_METRICS:
            errors.append(f"regressions[{i}].metrique invalide : {r.get('metrique')}")
        if r.get("severite") not in ALLOWED_SEV:
            errors.append(f"regressions[{i}].severite invalide")
        for k in ("valeur_v1", "valeur_v2", "variation_pct"):
            if not isinstance(r.get(k), (int, float)):
                errors.append(f"regressions[{i}].{k} doit être un nombre")
    if not isinstance(analysis.get("goulots", []), list):
        errors.append("'goulots' doit être une liste")
    else:
        for i, g in enumerate(analysis.get("goulots", [])):
            if not isinstance(g, dict) or g.get("endpoint") not in endpoints:
                errors.append(f"goulots[{i}].endpoint '{g.get('endpoint') if isinstance(g, dict) else g}' "
                              f"n'existe pas dans le JSON")
    if analysis.get("verdict") == "OK" and analysis.get("regressions"):
        errors.append("verdict OK mais des régressions sont listées")
    return errors


def completeness(analysis: dict, summary: dict) -> list[str]:
    """GARDE-FOU : chaque écart que le détecteur statistique juge important doit être, soit
    listé dans "regressions", soit justifié dans "variations_ecartees". L'IA a le droit d'être
    en désaccord avec la règle, mais pas d'oublier silencieusement un endpoint."""
    listed = {(r.get("endpoint"), r.get("type")) for r in analysis.get("regressions", [])}
    explained = {v.get("endpoint") for v in analysis.get("variations_ecartees", [])}
    errors = []
    for f in rule_based_detection(summary["endpoints"])["regressions"]:
        if (f["endpoint"], f["type"]) not in listed and f["endpoint"] not in explained:
            e = next(x for x in summary["endpoints"] if x["endpoint"] == f["endpoint"])
            detail = (f"erreurs v2 {e['v2']['taux_erreur_pct']} % (+{e['variation_erreurs_points']} pts)"
                      if f["type"] == "erreurs" else
                      f"p95 {e['variation_pct']['p95']:+} %, p99 {e['variation_pct']['p99']:+} %")
            errors.append(f"L'endpoint '{f['endpoint']}' présente un écart important ({f['type']} : "
                          f"{detail}) mais n'apparaît ni dans 'regressions' ni dans "
                          f"'variations_ecartees'. Classe-le ou explique pourquoi ce n'est pas une régression.")
    return errors


def complete_with_guardrail(analysis: dict, summary: dict) -> list[str]:
    """Dernier recours : ajoute les écarts que l'IA n'a ni listés ni justifiés, en les marquant
    clairement comme ajoutés par le garde-fou (aucune régression n'est perdue en silence)."""
    listed = {(r.get("endpoint"), r.get("type")) for r in analysis.get("regressions", [])}
    explained = {v.get("endpoint") for v in analysis.get("variations_ecartees", [])}
    eps = {e["endpoint"]: e for e in summary["endpoints"]}
    added = []
    for f in rule_based_detection(summary["endpoints"])["regressions"]:
        if (f["endpoint"], f["type"]) in listed or f["endpoint"] in explained:
            continue
        e = eps[f["endpoint"]]
        if f["type"] == "erreurs":
            m, var = "taux_erreur_pct", e["variation_erreurs_points"]
        else:
            m = "p99_ms" if (e["variation_pct"]["p99"] or 0) > (e["variation_pct"]["p95"] or 0) else "p95_ms"
            var = e["variation_pct"][m.replace("_ms", "")]
        analysis.setdefault("regressions", []).append({
            "endpoint": f["endpoint"], "type": f["type"], "metrique": m,
            "valeur_v1": e["v1"][m], "valeur_v2": e["v2"][m], "variation_pct": var,
            "severite": f["severite"],
            "preuve": "Ajouté par le garde-fou : la règle statistique signale cet écart et l'IA ne l'a "
                      "ni listé ni justifié malgré les demandes de correction.",
            "cause_probable": "(non analysée par l'IA)", "confiance": None, "source": "garde-fou"})
        added.append(f"{f['endpoint']} ({f['type']})")
    if added and analysis.get("verdict") == "OK":
        analysis["verdict"] = "REGRESSION"
    return added


# --------------------------------------------------------------------------- #
# Pipeline de l'agent
# --------------------------------------------------------------------------- #
def run(summary_path, out_json, out_md, trace_path, prompt_version, temperature, context=None,
        max_retries=2):
    summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))
    endpoints = {e["endpoint"] for e in summary["endpoints"]}
    sys_analyste = (ROOT / f"prompts/analyste_{prompt_version}.md").read_text(encoding="utf-8")
    sys_redacteur = (ROOT / f"prompts/redacteur_{prompt_version}.md").read_text(encoding="utf-8")
    trace = {"date": datetime.now().isoformat(timespec="seconds"),
             "version_prompts": prompt_version, "temperature": temperature, "etapes": []}
    # On efface les anciens résultats : en cas d'échec, l'évaluation ne doit jamais relire
    # par erreur l'analyse d'un lancement précédent.
    for old_file in (out_json, out_md, trace_path):
        Path(old_file).unlink(missing_ok=True)

    # --- Étape 1 : analyste (avec boucle de correction) ---
    # JSON compact (sans espaces) : environ 30 % de tokens en moins
    user = ("Voici le résumé JSON du test de charge :\n\n"
            + json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
    if context:
        # Description de l'application fournie par l'équipe (facultative) : aide à formuler les causes.
        # Elle ne doit JAMAIS contenir la liste des régressions attendues.
        ctx = Path(context).read_text(encoding="utf-8").strip()
        user = ("CONTEXTE DE L'APPLICATION (fourni par l'équipe) :\n" + ctx + "\n\n" + user)
        trace["contexte"] = context
    analysis, attempts, best = None, 0, None
    while attempts <= max_retries:
        attempts += 1
        res = call_llm(sys_analyste, user, temperature, json_mode=True)
        step = {"role": "analyste", "tentative": attempts, "prompt_utilisateur": user, **res}
        try:
            analysis = extract_json(res["texte"])
            errs = validate(analysis, endpoints)
            if not errs:
                errs = completeness(analysis, summary)
                if errs:
                    best = analysis   # valide mais incomplète : gardée en dernier recours
        except (ValueError, json.JSONDecodeError) as exc:
            errs = [f"JSON invalide : {exc}"]
        step["erreurs_validation"] = errs
        trace["etapes"].append(step)
        print(f"[analyste] tentative {attempts} : {res['duree_s']} s, "
              f"{'OK' if not errs else str(len(errs)) + ' erreur(s)'}")
        if not errs:
            break
        user = (f"{user}\n\nTa réponse précédente était invalide :\n- " + "\n- ".join(errs) +
                "\nCorrige et renvoie UNIQUEMENT l'objet JSON complet.")
        analysis = None
    added = []
    if analysis is None and best is not None:
        analysis = best
        added = complete_with_guardrail(analysis, summary)
        print("   ATTENTION : l'IA n'a pas traité tous les écarts ; ajoutés par le garde-fou : "
              + ", ".join(added))
    if analysis is None:
        Path(trace_path).write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
        raise SystemExit("Échec : le modèle n'a pas produit de JSON valide (voir ai_trace.json)")

    analysis["_meta"] = {"modele": res["modele"], "fournisseur": res["fournisseur"],
                         "tentatives": attempts, "version_prompts": prompt_version,
                         "ajouts_garde_fou": added}
    Path(out_json).write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- Étape 2 : rédacteur ---
    user2 = ("ANALYSE :\n" + json.dumps({k: v for k, v in analysis.items() if k != "_meta"},
                                        ensure_ascii=False, separators=(",", ":"))
             + "\n\nRÉSUMÉ :\n" + json.dumps(summary["global"], ensure_ascii=False, separators=(",", ":")))
    res2 = call_llm(sys_redacteur, user2, temperature)
    trace["etapes"].append({"role": "redacteur", "tentative": 1, "prompt_utilisateur": user2, **res2})
    md = re.sub(r"^```(?:markdown)?\s*|```\s*$", "", res2["texte"].strip())
    Path(out_md).write_text(md, encoding="utf-8")
    print(f"[rédacteur] {res2['duree_s']} s")

    trace["total"] = {
        "duree_s": round(sum(s["duree_s"] for s in trace["etapes"]), 2),
        "tokens_entree": sum((s["tokens"].get("entree") or 0) for s in trace["etapes"]),
        "tokens_sortie": sum((s["tokens"].get("sortie") or 0) for s in trace["etapes"]),
    }
    Path(trace_path).write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Verdict IA : {analysis['verdict']} - {len(analysis['regressions'])} régression(s)"
          + (f" dont {len(added)} ajoutée(s) par le garde-fou" if added else ""))
    return analysis


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summary", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "summary.json"))
    p.add_argument("--out", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "ai_analysis.json"))
    p.add_argument("--report", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "rapport_ia.md"))
    p.add_argument("--trace", default=str(Path(__file__).resolve().parent.parent.parent / "resultats" / "dernier" / "ai_trace.json"))
    p.add_argument("--prompts", default="v7", help="version des prompts (prompts/analyste_<v>.md)")
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--context", help="fichier texte décrivant l'application (facultatif)")
    a = p.parse_args()
    run(a.summary, a.out, a.report, a.trace, a.prompts, a.temperature, a.context)


if __name__ == "__main__":
    main()

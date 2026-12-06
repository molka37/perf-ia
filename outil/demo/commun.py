"""Fonctions et styles partagés par les pages de l'interface de démonstration."""
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import streamlit as st

OUTIL = Path(__file__).resolve().parent.parent          # dossier outil/
REPO = OUTIL.parent                                      # racine du dépôt perf-ia
RESULTATS = REPO / "resultats"
PROJETS = REPO / "projets-test"
PROMPTS = OUTIL / "prompts"
PREFS = RESULTATS / ".demo.json"                         # réglages de l'interface (non versionnés)

# Couleurs (palette validée daltonisme ; un statut est toujours accompagné d'une icône et d'un texte)
C_IA, C_REGLE = "#2a78d6", "#eb6834"
OK, CRIT, MAJ, MIN = "#0ca30c", "#d03b3b", "#ec835a", "#fab219"
TEXT2, GRID, SURFACE = "#52514e", "#e8e7e3", "#fcfcfb"

CSS = """
<style>
  .block-container {padding-top: 2rem; max-width: 1300px;}
  .kpi {border: 1px solid #e3e2de; border-radius: 10px; padding: 12px 14px; background: #fcfcfb; height: 100%;}
  .kpi .lbl {color: #52514e; font-size: .82rem;}
  .kpi .val {font-size: 1.45rem; font-weight: 600; color: #0b0b0b; line-height: 1.3;}
  .kpi .sub {font-size: .85rem; color: #52514e;}
  .carte {border: 1px solid #e3e2de; border-radius: 10px; padding: 14px 16px; background: #fcfcfb; margin-bottom: 10px;}
  .etape {display:inline-block; min-width: 1.6rem; text-align:center; border-radius: 999px;
          background:#2a78d6; color:white; font-weight:600; margin-right:.4rem;}
</style>
"""


def style():
    st.markdown(CSS, unsafe_allow_html=True)


def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="kpi"><div class="lbl">{label}</div><div class="val">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def jload(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else None
    except (json.JSONDecodeError, OSError):
        return None


def prefs() -> dict:
    return jload(PREFS) or {}


def save_prefs(**kv):
    p = prefs()
    p.update(kv)
    RESULTATS.mkdir(exist_ok=True)
    PREFS.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def applications() -> list[dict]:
    """Applications testées : un dossier de projets-test/ qui contient perf-ia.json."""
    apps = []
    for cfg in sorted(PROJETS.glob("*/perf-ia.json")):
        d = cfg.parent
        apps.append({"nom": d.name, "dossier": d, "config": jload(cfg) or {},
                     "versions_dossiers": (d / "v1").is_dir() and (d / "v2").is_dir(),
                     "verite": jload(d / "ground_truth.json"),
                     "contexte": (d / "contexte.md").read_text(encoding="utf-8") if (d / "contexte.md").exists() else None})
    return apps


NOMS_APPS = {"shopapi": "ShopAPI (API e-commerce, créée pour le projet)",
             "bibliotheque": "Bibliothèque (API, créée pour le projet)",
             "bakerydemo": "Wagtail Bakery Demo (vraie application GitHub)"}


# --------------------------------------------------------------------------- #
# Ajouter une application depuis l'interface (formulaire de la page 2)
# --------------------------------------------------------------------------- #
NOM_VALIDE = re.compile(r"[a-z0-9][a-z0-9_-]{1,29}")


def lire_env(texte: str):
    """Lignes « NOM=valeur » -> ({nom: valeur}, [erreurs])."""
    env, erreurs = {}, []
    for i, ligne in enumerate((texte or "").splitlines(), 1):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if "=" not in ligne:
            erreurs.append(f"Variables d'environnement, ligne {i} : « {ligne} » (attendu : NOM=valeur).")
            continue
        k, v = ligne.split("=", 1)
        env[k.strip()] = v.strip()
    return env, erreurs


def _lignes(texte: str) -> list[str]:
    return [l.strip() for l in (texte or "").splitlines() if l.strip()]


def verifier_application(nom, jmx, demarrage, env_txt="", installation="", preparation="", gt=None):
    """Vérifie les données du formulaire AVANT de rien écrire.
    Retourne (erreurs, avertissements, labels des requêtes du plan JMeter)."""
    erreurs, avertissements, labels = [], [], []
    if not NOM_VALIDE.fullmatch(nom or ""):
        erreurs.append("Nom invalide : 2 à 30 caractères, lettres minuscules, chiffres, - et _ (ex. monapp).")
    elif (PROJETS / nom).exists():
        erreurs.append(f"Une application « {nom} » existe déjà (dossier projets-test/{nom}).")

    # Le plan JMeter
    if not jmx:
        erreurs.append("Déposez le plan de test JMeter (.jmx).")
    else:
        try:
            root = ET.fromstring(jmx)
        except ET.ParseError as e:
            root = None
            erreurs.append(f"Le fichier .jmx n'est pas un XML valide ({e}).")
        if root is not None:
            if root.tag != "jmeterTestPlan":
                erreurs.append("Ce fichier n'est pas un plan de test JMeter (balise <jmeterTestPlan> absente).")
            else:
                labels = sorted({s.get("testname") or "(sans nom)" for s in root.iter("HTTPSamplerProxy")})
                if not labels:
                    erreurs.append("Le plan ne contient aucune requête HTTP (élément « HTTP Request »).")
                texte = jmx.decode("utf-8", errors="replace")

                def lit(prop):
                    return f"__P({prop}" in texte or f"__property({prop}" in texte
                for prop, quoi in (("host", "l'adresse du serveur"), ("port", "le port")):
                    if not lit(prop):
                        erreurs.append(f"Le plan doit lire {quoi} par la propriété JMeter ${{__P({prop},valeur)}} : "
                                       "l'outil démarre l'application sur un port qu'il choisit lui-même.")
                for prop, quoi in (("users", "le nombre d'utilisateurs"), ("ramp", "la montée en charge"),
                                   ("duration", "la durée")):
                    if not lit(prop):
                        avertissements.append(f"Le plan ne lit pas ${{__P({prop},valeur)}} : {quoi} du formulaire "
                                              "sera ignoré (ce sont les valeurs écrites dans le plan qui comptent).")

    # Les commandes
    demarrage = (demarrage or "").strip()
    env, e_env = lire_env(env_txt)
    erreurs += e_env
    if not demarrage:
        erreurs.append("Indiquez la commande de démarrage de l'application.")
    else:
        try:
            demarrage.format(port=8101, python="python")
        except (KeyError, IndexError, ValueError) as e:
            erreurs.append("Dans la commande de démarrage, seuls {port} et {python} sont permis entre accolades "
                           f"({e!r}).")
        if "{port}" not in demarrage and not any("{port}" in v for v in env.values()):
            erreurs.append("L'application doit écouter sur le port choisi par l'outil : mettez {port} dans la "
                           "commande (ex. --port {port}) ou dans une variable d'environnement (ex. SERVER_PORT={port}).")
    for titre, cmds in (("installation", _lignes(installation)), ("préparation", _lignes(preparation))):
        for c in cmds:
            try:
                c.format(python="python")
            except (KeyError, IndexError, ValueError) as e:
                erreurs.append(f"Commande de {titre} « {c} » : seul {{python}} est permis entre accolades ({e!r}).")

    # Vérité terrain facultative
    if gt:
        try:
            data = json.loads(gt.decode("utf-8-sig"))
            if not isinstance(data, dict) or not isinstance(data.get("regressions"), list):
                raise ValueError("clé « regressions » (liste) absente")
        except (ValueError, UnicodeDecodeError) as e:
            erreurs.append(f"Vérité terrain : JSON invalide ({e}). Modèle : projets-test/shopapi/ground_truth.json.")
    return erreurs, avertissements, labels


def creer_application(nom, jmx, *, demarrage, demarrage_windows="", verification="/", attente=90,
                      utilisateurs=10, montee=5, duree=60, installation="", preparation="", env_txt="",
                      dossier_app="", contexte="", gt=None, depot_url="") -> Path:
    """Crée projets-test/<nom>/ (plan .jmx + perf-ia.json + fichiers facultatifs). À appeler après
    verifier_application. Si l'écriture échoue, le dossier à moitié créé est supprimé."""
    d = PROJETS / nom
    d.mkdir(parents=True, exist_ok=False)
    try:
        cfg = {"_description": f"{nom} : application ajoutée depuis l'interface.",
               "demarrage": demarrage.strip()}
        if demarrage_windows.strip():
            cfg["demarrage_windows"] = demarrage_windows.strip()
        env, _ = lire_env(env_txt)
        if env:
            cfg["env"] = env
        if installation.strip():
            cfg["installation"] = installation.strip()
        if _lignes(preparation):
            cfg["preparation"] = _lignes(preparation)
        cfg.update({"plan_jmeter": f"{nom}.jmx", "verification": verification.strip() or "/",
                    "attente_demarrage_s": int(attente), "utilisateurs": int(utilisateurs),
                    "montee_s": int(montee), "duree_s": int(duree)})
        if dossier_app.strip():
            cfg["dossier_app"] = dossier_app.strip()
        if depot_url.strip():
            cfg["depot_url"] = depot_url.strip()
        (d / f"{nom}.jmx").write_bytes(jmx)
        if contexte.strip():
            (d / "contexte.md").write_text(contexte.strip() + "\n", encoding="utf-8")
            cfg["contexte"] = "contexte.md"
        if gt:
            (d / "ground_truth.json").write_bytes(gt)
            cfg["verite_terrain"] = "ground_truth.json"
        (d / "perf-ia.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return d


def url_depot_valide(url: str) -> bool:
    """URL de dépôt Git acceptée : https://, http://, ssh:// ou git@hote:chemin (jamais une option git)."""
    return bool(re.match(r"^(https?://|ssh://|git@)[^\s]+$", url.strip()))


def cloner_depot(nom: str, url: str) -> tuple[bool, str, str]:
    """Clone l'application EN DEHORS de perf-ia (dossier voisin « depots/<nom> »).
    Renvoie (réussi, chemin du clone, message). Si le clone existe déjà, il est réutilisé."""
    cible = REPO.parent / "depots" / nom
    if (cible / ".git").exists():
        return True, str(cible), "dépôt déjà cloné, réutilisé"
    if cible.exists() and any(cible.iterdir()):
        return False, str(cible), f"le dossier {cible} existe déjà et n'est pas un dépôt Git"
    cible.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run(["git", "clone", "--", url.strip(), str(cible)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(cible), f"git clone impossible : {exc}"
    if r.returncode != 0:
        return False, str(cible), (r.stderr or r.stdout).strip()[-400:]
    return True, str(cible), "dépôt cloné"


def experiences() -> list[Path]:
    """Dossiers de resultats/ contenant une analyse, du plus récent au plus ancien."""
    if not RESULTATS.exists():
        return []
    ds = [d for d in RESULTATS.iterdir() if d.is_dir() and (d / "summary.json").exists()]
    return sorted(ds, key=lambda d: (d / "summary.json").stat().st_mtime, reverse=True)


def git(repo, *args) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def app_de(dossier: Path) -> str:
    """Application testée dans une expérience (d'après versions.json ou le nom du dossier)."""
    v = jload(dossier / "versions.json") or {}
    if isinstance(v.get("application"), str) and (PROJETS / v["application"]).is_dir():
        return v["application"]          # écrit par mesurer.py : fonctionne pour toute application ajoutée
    texte = " ".join(str(v.get(k, {}).get("message", "")) for k in ("v1", "v2")).replace("\\", "/")
    for nom in NOMS_APPS:
        if f"projets-test/{nom}/" in texte + "/" or dossier.name.lower().startswith(nom):
            return nom
    ev = jload(dossier / "evaluation.json") or {}
    eps = " ".join(r.get("endpoint", "") for r in ev.get("verite_terrain", []))
    if "/api/livres" in eps or "/api/emprunts" in eps:
        return "bibliotheque"
    if "/breads/" in eps or "/locations/" in eps:
        return "bakerydemo"
    if "/checkout" in eps or "/orders/" in eps:
        return "shopapi"
    return "autre"


def ligne_bilan(d: Path) -> dict:
    """Indicateurs d'une expérience (une ligne du bilan de l'IA)."""
    ev, aa_ev = jload(d / "evaluation.json") or {}, jload(d / "aa_evaluation.json") or {}
    ai, aa_ai = jload(d / "ai_analysis.json") or {}, jload(d / "aa_ai_analysis.json") or {}
    regle = jload(d / "baseline.json") or {}
    val = jload(d / "validation_humaine.json") or {}
    v = jload(d / "versions.json") or {}
    meta = ai.get("_meta", {})
    rm, cout = ev.get("rapport_markdown", {}), ev.get("cout", {})

    def pct(x):
        return None if x is None else round(100 * x)

    return {
        "Expérience": d.name,
        "Application": app_de(d),
        "Versions": f"{v.get('v1', {}).get('sha', 'v1')} → {v.get('v2', {}).get('sha', 'v2')}" if v else "v1 → v2",
        "Modèle": meta.get("modele", "– (sans IA)"),
        "Verdict IA": ai.get("verdict", "–"),
        "Verdict règle": regle.get("verdict", "–"),
        "Régressions réelles": len(ev.get("verite_terrain", [])) or None,
        "Rappel IA (%)": pct(ev.get("ia", {}).get("rappel")),
        "Précision IA (%)": pct(ev.get("ia", {}).get("precision")),
        "Rappel IA seule (%)": pct(ev.get("ia_seule", ev.get("ia", {})).get("rappel")) if ev.get("ia") else None,
        "Rappel règle (%)": pct(ev.get("sans_ia", {}).get("rappel")),
        "Précision règle (%)": pct(ev.get("sans_ia", {}).get("precision")),
        "Goulots P (%)": pct(ev.get("goulots", {}).get("precision")),
        "Goulots R (%)": pct(ev.get("goulots", {}).get("rappel")),
        "Sévérités (%)": pct(ev.get("severite", {}).get("exactitude")),
        "Chiffres JSON (%)": pct(ev.get("chiffres_json", {}).get("taux_corrects")),
        "Nombres inventés": (f"{len(rm.get('nombres_introuvables', []))} / {rm.get('nombres_verifies')}"
                             if rm else None),
        "A/A verdict IA": aa_ai.get("verdict") if aa_ai else None,
        "A/A fausses alertes IA": (len(aa_ev.get("ia", {}).get("faux_positifs", [])) if aa_ev.get("ia") else None),
        "Validation (%)": pct(val.get("taux_acceptees")),
        "Validées": f"{sum(c['decision'].startswith('✅') for c in val.get('conclusions', []))} / {val.get('total')}"
                    if val else None,
        "Tokens": (cout.get("tokens_entree") or 0) + (cout.get("tokens_sortie") or 0) if cout else None,
        "Durée IA (s)": cout.get("duree_s"),
        "_mock": "mock" in str(meta.get("modele", "")).lower(),
    }


BRUIT = ("WARN StatusConsoleListener", "WARNING: ", "DJANGO_SECRET_KEY", "HINT:", "System check identified",
         "WARNINGS:", "wagtailadmin.W003", "Creating summariser", "Waiting for possible Shutdown",
         "Picked up _JAVA_OPTIONS", "Picked up JAVA_TOOL_OPTIONS")


def executer(cmd, titre="En cours…", filtre=True):
    """Lance une commande, affiche son journal en direct ; renvoie (code de sortie, lignes)."""
    import os
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    with st.status(titre, expanded=True) as status:
        etape, boite, lignes = st.empty(), st.empty(), []
        proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for ligne in proc.stdout:
            if filtre and any(b in ligne for b in BRUIT):
                continue
            lignes.append(ligne)
            if ligne.lstrip().startswith(("=== ", "$ ", "Verdict", "[analyste]", "[rédacteur]", "préparation",
                                          "démarrage", "préchauffage", "JMeter :", "Extraction")):
                etape.markdown(f"**Étape :** `{ligne.strip()[:130]}`")
            boite.code("".join(lignes[-40:]), language="text")
        code = proc.wait()
        status.update(label="Terminé" if code in (0, 1) else "Échec : voir le journal",
                      state="complete" if code in (0, 1) else "error", expanded=code not in (0, 1))
    return code, lignes


def info_jtl(path: Path):
    """(nombre de requêtes, nombre d'erreurs, date) d'un fichier .jtl, ou None s'il n'existe pas."""
    import csv
    from datetime import datetime
    if not Path(path).exists():
        return None
    n = err = 0
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            n += 1
            err += str(row.get("success", "")).lower() != "true"
    return n, err, datetime.fromtimestamp(Path(path).stat().st_mtime).strftime("%d/%m %H:%M")


def cmd_affichee(cmd) -> str:
    import os
    import sys
    parties = ["python" if c == sys.executable else c for c in cmd]
    return " ".join(f'"{c}"' if " " in c else c for c in parties).replace(str(REPO) + os.sep, "")
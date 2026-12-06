"""Page « 4. Analyser les .jtl » (phase 2) : statistiques, IA, évaluation."""
import os
import re
import sys
from datetime import datetime

import streamlit as st

from commun import (NOMS_APPS, OUTIL, PROJETS, RESULTATS, cmd_affichee, executer, info_jtl, jload, style)

sys.path.insert(0, str(OUTIL))
from env_local import charger_env  # noqa: E402

charger_env()
style()
st.title("Phase 2 : analyser les fichiers .jtl")
st.markdown("**Entrée : deux fichiers .jtl** (la référence et la nouvelle version). Notre outil calcule les "
            "statistiques (pandas), applique la règle sans IA, puis l'**IA** identifie les régressions et les "
            "goulots et rédige le rapport ; enfin l'IA est **évaluée** quand on connaît la bonne réponse.")

# --------------------------------------------------------------------------- #
# 1. Les fichiers .jtl
# --------------------------------------------------------------------------- #
st.markdown("#### 1. Les fichiers .jtl")
pretes = sorted([d for d in RESULTATS.iterdir() if (d / "v1.jtl").exists() and (d / "v2.jtl").exists()],
                key=lambda d: (d / "v2.jtl").stat().st_mtime, reverse=True) if RESULTATS.exists() else []
DEPOT = "📤 déposer mes propres fichiers .jtl"
noms = [d.name for d in pretes] + [DEPOT]
voulu = st.session_state.get("experience")
choix = st.selectbox("Expérience (dossier de resultats/ contenant v1.jtl et v2.jtl)", noms,
                     index=noms.index(voulu) if voulu in noms else 0)
uploads = {}
if choix == DEPOT:
    c1, c2, c3 = st.columns(3)
    uploads["v1.jtl"] = c1.file_uploader("v1.jtl (référence)", type=["jtl", "csv"])
    uploads["v2.jtl"] = c2.file_uploader("v2.jtl (nouvelle version)", type=["jtl", "csv"])
    uploads["v1_bis.jtl"] = c3.file_uploader("v1_bis.jtl (facultatif, test A/A)", type=["jtl", "csv"])
    exp = RESULTATS / re.sub(r"[^\w.-]", "_", st.text_input("Nom de l'expérience",
                                                            f"jtl_{datetime.now():%Y%m%d_%H%M}"))
    pret = bool(uploads["v1.jtl"] and uploads["v2.jtl"])
    aa = bool(uploads["v1_bis.jtl"])
    app_mesuree = None
else:
    exp = RESULTATS / choix
    cols = st.columns(3)
    for col, role in zip(cols, ["v1", "v2", "v1_bis"]):
        i = info_jtl(exp / f"{role}.jtl")
        n = f"{i[0]:,}".replace(",", " ") if i else ""
        col.markdown(f"{'✅' if i else '⬜'} `{role}.jtl`" + (f" : {n} requêtes, {i[1]} erreur(s)"
                                                            if i else " : absent (pas de test A/A)"))
    pret, aa = True, (exp / "v1_bis.jtl").exists()
    app_mesuree = (jload(exp / "versions.json") or {}).get("application")

# --------------------------------------------------------------------------- #
# 2. Options
# --------------------------------------------------------------------------- #
st.markdown("#### 2. Options")
connues = [p.parent.name for p in sorted(PROJETS.glob("*/ground_truth.json"))]
AUCUNE = "aucune (application inconnue : les étudiants valident)"
opts = connues + [AUCUNE]
app = st.selectbox("Bonne réponse connue (vérité terrain) pour évaluer l'IA", opts,
                   index=opts.index(app_mesuree) if app_mesuree in opts else len(opts) - 1,
                   format_func=lambda a: f"{NOMS_APPS.get(a, a)} : régressions injectées" if a in connues else a)
avec_ia = st.toggle("Analyse par l'IA", value=True)
if avec_ia and os.getenv("LLM_PROVIDER", "ollama") != "ollama" and not os.getenv("LLM_API_KEY"):
    st.warning("Aucune clé d'IA dans le fichier .env : l'analyse se fera sans IA.")
    avec_ia = False
if avec_ia:
    st.caption(f"Modèle : **{os.getenv('LLM_MODEL', 'qwen2.5:7b')}** · clé lue dans le fichier .env")

cmd = [sys.executable, str(OUTIL / "perf_ia.py"), "compare", "--baseline", str(exp / "v1.jtl"),
       "--candidate", str(exp / "v2.jtl"), "--out", str(exp)]
if aa:
    cmd += ["--aa", str(exp / "v1_bis.jtl")]
if app in connues:
    cmd += ["--ground-truth", str(PROJETS / app / "ground_truth.json")]
    if (PROJETS / app / "contexte.md").exists():
        cmd += ["--context", str(PROJETS / app / "contexte.md")]
if not avec_ia:
    cmd.append("--no-ai")
with st.expander("Commande exécutée (la même que dans le terminal)"):
    st.code(cmd_affichee(cmd), language="bash")

# --------------------------------------------------------------------------- #
# 3. Analyser
# --------------------------------------------------------------------------- #
st.markdown("#### 3. Analyser")
if st.button("🤖 Analyser", type="primary", disabled=not pret):
    exp.mkdir(parents=True, exist_ok=True)
    for nom_f, f in uploads.items():
        if f is not None:
            (exp / nom_f).write_bytes(f.getvalue())
    code, lignes = executer(cmd, "Analyse en cours (statistiques, IA, évaluation)…")
    (exp / "journal_analyse.txt").write_text("".join(lignes), encoding="utf-8")
    if (exp / "summary.json").exists() and code in (0, 1):
        st.session_state["results_dir"] = str(exp)
        st.success(f"Analyse terminée : resultats/{exp.name}/")
        st.page_link("resultats.py", label="Voir les résultats et valider les conclusions", icon="📊")
    else:
        st.error("L'analyse a échoué. Fin du journal :")
        st.code("".join(lignes[-30:]), language="text")

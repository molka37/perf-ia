"""Page « Intégration continue » : les pipelines GitHub Actions et l'import d'un résultat de CI."""
import io
import re
import zipfile
from datetime import datetime

import streamlit as st

from commun import REPO, RESULTATS, git, style

style()
st.title("Intégration continue (GitHub Actions)")
st.markdown(
    "À **chaque push** qui modifie le code de l'application suivie, GitHub prend une machine vide, installe "
    "Java, JMeter et Python, puis lance **la même commande que sur le PC** : il compare le nouveau commit "
    "au précédent avec JMeter, les statistiques et l'IA. Le pipeline devient **rouge** en cas de "
    "régression, et le rapport de l'IA s'affiche dans le résumé du job. **La décision reste humaine.**")

url = git(REPO, "remote", "get-url", "origin")
m = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url or "")
if m:
    st.link_button("Ouvrir l'onglet Actions du dépôt sur GitHub", f"https://github.com/{m.group(1)}/actions")

st.subheader("Déroulement d'un pipeline")
st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent"; nodesep=0.2;
  node [shape=box, style="rounded,filled", fillcolor="#fcfcfb", color="#c9c8c3", fontname="Helvetica", fontsize=11];
  edge [color="#8a8984", arrowsize=0.7];
  push [label="git push\\n(code de l'appli modifié)"];
  inst [label="machine vide :\\nPython, Java, JMeter"];
  ref  [label="commit d'avant\\n= référence"];
  cmp  [label="perf_ia.py commits\\nJMeter x2 + stats + IA", fillcolor="#e8f0fb", color="#2a78d6"];
  res  [label="résumé du job\\n+ artefact (.jtl, rapport)"];
  ok   [label="OK : vert", fillcolor="#e7f6ee", color="#0ca30c"];
  ko   [label="REGRESSION : rouge", fillcolor="#fbe9e9", color="#d03b3b"];
  push -> inst -> ref -> cmp -> res; cmp -> ok; cmp -> ko;
}""")

st.subheader("Les fichiers des pipelines")
fichiers = sorted((REPO / ".github" / "workflows").glob("*.yml")) + \
    sorted((REPO / "projets-test").glob("*/ci-github-exemple.yml"))
noms = {"perf-commits.yml": "à chaque push : nouveau commit contre commit précédent",
        "performance.yml": "à la demande : v1 contre v2 + test A/A (évaluation de l'IA)",
        "ci-github-exemple.yml": "modèle à copier dans un autre projet"}
for f in fichiers:
    with st.expander(f"{f.relative_to(REPO)}  —  {noms.get(f.name, '')}"):
        st.code(f.read_text(encoding="utf-8"), language="yaml")

st.subheader("Importer le résultat d'un pipeline")
st.caption("Téléchargez l'artefact « resultats-comparaison-commits » en bas de la page du pipeline, puis "
           "déposez le .zip ici : il sera visible dans « Résultats et validation » et dans le bilan.")
z = st.file_uploader("Artefact de la CI (.zip)", type=["zip"])
if z is not None and st.session_state.get("ci_importe") != z.file_id:
    st.session_state["ci_importe"] = z.file_id
    dest = RESULTATS / f"ci_{datetime.now():%Y%m%d_%H%M%S}"
    with zipfile.ZipFile(io.BytesIO(z.getvalue())) as archive:
        noms_zip = archive.namelist()
        prefixe = ""
        if not any(n.endswith("summary.json") and "/" not in n for n in noms_zip):
            racines = [n[: -len("summary.json")] for n in noms_zip if n.endswith("summary.json")]
            prefixe = min(racines, key=len) if racines else ""
        dest.mkdir(parents=True, exist_ok=True)
        for n in noms_zip:
            if n.startswith(prefixe) and not n.endswith("/") and ".." not in n:
                cible = dest / n[len(prefixe):]
                cible.parent.mkdir(parents=True, exist_ok=True)
                cible.write_bytes(archive.read(n))
    if (dest / "summary.json").exists():
        st.session_state["results_dir"] = str(dest)
        st.success(f"Importé dans resultats/{dest.name}/")
        st.page_link("resultats.py", label="Voir ce résultat de CI", icon="📊")
    else:
        st.error("Ce zip ne contient pas de summary.json : est-ce bien l'artefact du pipeline ?")

"""Page d'accueil : le sujet, notre réponse, le pipeline et les chiffres clés."""
import streamlit as st

from commun import NOMS_APPS, applications, experiences, kpi, ligne_bilan, style

style()
st.title("perf-ia : analyse des résultats de performance et détection de régressions par IA")
st.caption("Sujet 11 · Projet de test logiciel assisté par IA")

st.markdown(
    "> *Un système d'IA lit les résultats d'exécution (temps de réponse, percentiles, débit, taux "
    "d'erreurs), identifie les goulots d'étranglement, rédige un rapport synthétique et détecte les "
    "régressions entre deux versions d'une application. Les conclusions de l'IA sont validées par les "
    "étudiants.*")

# --------------------------------------------------------------------------- #
# Chiffres clés (calculés à partir des expériences présentes dans resultats/)
# --------------------------------------------------------------------------- #
lignes = [ligne_bilan(d) for d in experiences()]
reelles = [l for l in lignes if l["Rappel IA (%)"] is not None and not l["_mock"]]
c = st.columns(5)
_apps = [a for a in applications() if a["nom"] != "petclinic"]
kpi(c[0], "Applications testées", len(_apps),
    "dont une vraie application GitHub (Bakery Demo)" if any(a["nom"] == "bakerydemo" for a in _apps) else "")
kpi(c[1], "Expériences analysées", len(lignes), "dossiers de resultats/")
if reelles:
    tot = sum(l["Régressions réelles"] or 0 for l in reelles)
    trouvees = sum(round((l["Rappel IA (%)"] or 0) * (l["Régressions réelles"] or 0) / 100) for l in reelles)
    kpi(c[2], "Régressions trouvées par l'IA", f"{trouvees} / {tot}", "sur les expériences avec vérité terrain")
    inv = [l["Nombres inventés"] for l in reelles if l["Nombres inventés"]]
    n_inv = sum(int(x.split(" / ")[0]) for x in inv)
    n_ver = sum(int(x.split(" / ")[1] or 0) for x in inv)
    kpi(c[3], "Nombres inventés dans les rapports", f"{n_inv} / {n_ver}", "nombres vérifiés automatiquement")
    val = [l["Validation (%)"] for l in reelles if l["Validation (%)"] is not None]
    kpi(c[4], "Conclusions validées par les étudiants",
        f"{round(sum(val) / len(val))} %" if val else "–", "moyenne des validations enregistrées")
else:
    kpi(c[2], "Régressions trouvées par l'IA", "–", "lancez une analyse avec IA")
    kpi(c[3], "Nombres inventés", "–")
    kpi(c[4], "Conclusions validées", "–")

st.write("")
st.subheader("Le pipeline")
st.caption("**Phase 1, mesurer** (étapes 1 à 3) : JMeter produit un .jtl par version.  ·  "
           "**Phase 2, analyser** (étapes 4 à 8) : notre outil lit les deux .jtl.")
def boite(titre, texte, couleur="#c9c8c3", fond="#fcfcfb"):
    return (f'<div class="pb" style="border-color:{couleur};background:{fond}"><b>{titre}</b>'
            f'<span>{texte}</span></div>')


FL = '<div class="fl">→</div>'
BLEU, ORANGE, VERT = ("#2a78d6", "#eef4fc"), ("#eb6834", "#fdf1eb"), ("#0ca30c", "#ecf7ec")
st.markdown("""
<style>
 .pipe {display:grid; grid-template-columns: 1fr 28px 1fr 28px 1fr 28px 1fr; align-items:stretch; gap:6px 0;}
 .pb {border:1.5px solid; border-radius:10px; padding:9px 11px; font-size:.92rem; line-height:1.3;}
 .pb b {display:block; margin-bottom:2px;} .pb span {color:#52514e; font-size:.84rem;}
 .fl {display:flex; align-items:center; justify-content:center; color:#8a8984; font-size:1.3rem;}
 .bas {grid-column: 7; text-align:center; color:#8a8984; font-size:1.3rem;}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="pipe">'
            + boite("1. Deux versions", "dossiers v1/v2 ou deux commits Git") + FL
            + boite("2. Apache JMeter", "plan .jmx : utilisateurs virtuels, requêtes réelles", *BLEU) + FL
            + boite("3. Résultats JMeter", "v1.jtl, v2.jtl + rapports HTML") + FL
            + boite("4. Statistiques", "pandas, scipy : p50 p95 p99, débit, erreurs, tests") +
            '<div></div><div></div><div></div><div></div><div></div><div></div><div class="bas">↓</div>'
            + boite("8. Validation", "par les étudiants : chaque conclusion acceptée ou rejetée", *VERT)
            + '<div class="fl">←</div>'
            + boite("7. IA rédacteur", "rapport synthétique (Markdown)", *BLEU) + '<div class="fl">←</div>'
            + boite("6. Garde-fou", "règle sans IA : aucun oubli silencieux", *ORANGE) + '<div class="fl">←</div>'
            + boite("5. IA analyste", "régressions et goulots, JSON validé", *BLEU)
            + '</div>', unsafe_allow_html=True)
st.markdown('<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:8px">'
            + boite("Évaluation de l'IA", "vérité terrain (régressions injectées), test A/A, chiffres vérifiés, "
                    "comparaison avec la règle sans IA, coût")
            + boite("Intégration continue", "GitHub Actions : à chaque commit, nouvelle version contre "
                    "précédente ; rouge en cas de régression")
            + '</div>', unsafe_allow_html=True)


gauche, droite = st.columns([3, 2], gap="large")

# --------------------------------------------------------------------------- #
# Le sujet et la démo
# --------------------------------------------------------------------------- #
with gauche:
    st.subheader("Le sujet, et où il est traité")
    st.markdown("""
| Demande du sujet | Dans perf-ia |
|---|---|
| lire les **résultats d'exécution** (temps, percentiles, débit, erreurs) | JMeter → `.jtl` → `analysis/analyze.py` (pandas) |
| identifier les **goulots d'étranglement** | IA analyste + goulots de référence calculés sans IA |
| rédiger un **rapport synthétique** | IA rédacteur → `rapport_ia.md` |
| détecter les **régressions entre deux versions** | dossiers v1/v2 ou **deux commits Git** |
| conclusions **validées par les étudiants** | onglet *Validation* du tableau de bord |
| pistes : JTL, rapports HTML, Python/pandas, **CI** | les quatre, + tableau de bord Streamlit |
""")

# --------------------------------------------------------------------------- #
# Comment suivre la démo
# --------------------------------------------------------------------------- #
with droite:
    st.subheader("Suivre la démonstration")
    etapes = [
        ("🧩 Applications testées", "les applications, leur plan de test JMeter (.jmx), et le vrai code "
                                    "modifié dans la nouvelle version de Bakery Demo"),
        ("⏱️ Mesurer avec JMeter", "phase 1 : JMeter joue le .jmx sur chaque version → un fichier .jtl "
                                   "par version (bouton, ou commande dans le terminal)"),
        ("🤖 Analyser les .jtl", "phase 2 : notre outil lit les deux .jtl : statistiques, IA, rapport, "
                                 "évaluation de l'IA"),
        ("📊 Résultats et validation", "graphiques par endpoint, rapport de l'IA, sa note, et la "
                                       "validation de chaque conclusion par les étudiants"),
        ("🧪 Bilan de l'IA", "toutes les expériences côte à côte : IA contre règle sans IA, "
                             "hallucinations, test A/A, coût"),
        ("✍️ Le prompt de l'IA", "les deux prompts (analyste, rédacteur) et le journal de prompts"),
        ("⚙️ Intégration continue", "à chaque commit, les deux phases s'enchaînent sur GitHub"),
    ]
    for i, (titre, texte) in enumerate(etapes, 1):
        st.markdown(f'<div class="carte"><span class="etape">{i + 1}</span><b>{titre}</b><br>'
                    f'<span style="color:#52514e">{texte}</span></div>', unsafe_allow_html=True)

    st.subheader("Applications")
    for app in applications():
        cfg = app["config"]
        n = len((app["verite"] or {}).get("regressions", []))
        mode = "dossiers v1/ et v2/" if app["versions_dossiers"] else "deux commits Git"
        st.markdown(f"- **{NOMS_APPS.get(app['nom'], app['nom'])}** : {mode}"
                    + (f", {n} régressions connues" if n else ", pas de vérité terrain"))

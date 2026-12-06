"""Page « Bilan de l'IA » : toutes les expériences côte à côte (IA contre règle sans IA)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from commun import C_IA, C_REGLE, GRID, NOMS_APPS, TEXT2, experiences, kpi, ligne_bilan, style

style()
st.title("Bilan de l'IA sur toutes les expériences")
st.caption("Chaque dossier de resultats/ est une expérience. Les régressions « réelles » sont celles que nous "
           "avons injectées (vérité terrain) : c'est ce qui permet de noter l'IA.")

lignes = [ligne_bilan(d) for d in experiences()]
if not lignes:
    st.info("Aucune expérience dans resultats/. Lancez une analyse depuis la page « Lancer une analyse ».")
    st.stop()

df = pd.DataFrame(lignes)
f1, f2 = st.columns([3, 1])
apps = sorted(df["Application"].unique())
choix = f1.multiselect("Applications", apps, default=apps, format_func=lambda a: NOMS_APPS.get(a, a))
avec_mock = f2.toggle("Inclure les essais « mock »", value=False,
                      help="Essais faits avec le faux serveur d'IA de test (pas un vrai modèle)")
df = df[df["Application"].isin(choix) & (avec_mock | ~df["_mock"])]
evalues = df[df["Rappel IA (%)"].notna()]

# --------------------------------------------------------------------------- #
# Indicateurs
# --------------------------------------------------------------------------- #
c = st.columns(5)
kpi(c[0], "Expériences affichées", len(df), f"{len(evalues)} avec vérité terrain et IA")
if len(evalues):
    kpi(c[1], "Rappel moyen", f"{evalues['Rappel IA (%)'].mean():.0f} % IA",
        f"règle sans IA : {evalues['Rappel règle (%)'].mean():.0f} %")
    kpi(c[2], "Précision moyenne", f"{evalues['Précision IA (%)'].mean():.0f} % IA",
        f"règle sans IA : {evalues['Précision règle (%)'].mean():.0f} %")
    g = evalues["Goulots R (%)"].dropna()
    kpi(c[3], "Goulots retrouvés (rappel)", f"{g.mean():.0f} %" if len(g) else "–",
        "goulots de référence calculés sans IA")
    v = evalues["Validation (%)"].dropna()
    kpi(c[4], "Conclusions validées", f"{v.mean():.0f} %" if len(v) else "–",
        "acceptées par les étudiants")
st.write("")

# --------------------------------------------------------------------------- #
# Graphique : IA contre règle sans IA (rappel et précision)
# --------------------------------------------------------------------------- #
if len(evalues):
    st.subheader("L'IA fait-elle mieux qu'une règle statistique fixe ?")
    e = evalues.iloc[::-1]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                        subplot_titles=("Rappel : régressions réelles trouvées",
                                        "Précision : alertes qui sont de vraies régressions"))
    for col, (cle_ia, cle_regle) in enumerate([("Rappel IA (%)", "Rappel règle (%)"),
                                              ("Précision IA (%)", "Précision règle (%)")], 1):
        for nom, cle, couleur in [("Règle sans IA", cle_regle, C_REGLE), ("IA (+ garde-fou)", cle_ia, C_IA)]:
            fig.add_bar(y=e["Expérience"], x=e[cle], name=nom, orientation="h", marker_color=couleur,
                        text=[f"{x:.0f} %" for x in e[cle]], textposition="outside", cliponaxis=False,
                        textfont=dict(color=TEXT2, size=12), showlegend=(col == 1),
                        hovertemplate=f"<b>%{{y}}</b><br>{nom} : %{{x:.0f}} %<extra></extra>",
                        row=1, col=col)
    fig.update_layout(barmode="group", height=110 + 70 * len(e), margin=dict(l=10, r=40, t=40, b=10),
                      plot_bgcolor="#fcfcfb", paper_bgcolor="rgba(0,0,0,0)", barcornerradius=4,
                      bargap=0.3, bargroupgap=0.1, font=dict(size=13),
                      legend=dict(orientation="h", y=-0.12, x=0, traceorder="reversed"))
    fig.update_xaxes(range=[0, 115], gridcolor=GRID, ticksuffix=" %", color=TEXT2)
    fig.update_yaxes(color=TEXT2)
    fig.update_annotations(font=dict(size=13, color=TEXT2))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# --------------------------------------------------------------------------- #
# Tableaux
# --------------------------------------------------------------------------- #
pct = {k: st.column_config.ProgressColumn(k, min_value=0, max_value=100, format="%d %%")
       for k in ["Rappel IA (%)", "Précision IA (%)", "Rappel règle (%)", "Précision règle (%)",
                 "Goulots P (%)", "Goulots R (%)", "Sévérités (%)", "Chiffres JSON (%)", "Validation (%)"]}
st.subheader("Détection des régressions et des goulots")
cols1 = ["Expérience", "Application", "Versions", "Modèle", "Régressions réelles",
         "Rappel IA (%)", "Précision IA (%)", "Rappel IA seule (%)", "Rappel règle (%)", "Précision règle (%)",
         "Goulots P (%)", "Goulots R (%)", "Sévérités (%)"]
st.dataframe(df[cols1], hide_index=True, width="stretch", column_config=pct)

st.subheader("Fiabilité, test A/A, validation humaine et coût")
cols2 = ["Expérience", "Verdict IA", "Verdict règle", "Chiffres JSON (%)", "Nombres inventés",
         "A/A verdict IA", "A/A fausses alertes IA", "Validation (%)", "Validées", "Tokens", "Durée IA (s)"]
st.dataframe(df[cols2], hide_index=True, width="stretch", column_config=pct)

with st.expander("Définition des indicateurs"):
    st.markdown("""
- **Rappel** : régressions réelles trouvées ÷ régressions réelles (en a-t-on oublié ?).
- **Précision** : vraies régressions ÷ régressions annoncées (y a-t-il des fausses alertes ?).
- **IA seule** : avant que le garde-fou n'ajoute ce que l'IA a oublié et que la règle a vu.
- **Goulots P / R** : précision et rappel des goulots cités par l'IA, comparés aux goulots calculés sans IA
  (part du temps total ≥ 1,5 × la part équitable, p95 ≥ 2 × le p95 médian, ou ≥ 1 % d'erreurs).
- **Chiffres JSON** : valeurs recopiées par l'IA qui correspondent vraiment aux mesures.
- **Nombres inventés** : nombres du rapport introuvables dans les mesures (hallucinations) / nombres vérifiés.
- **A/A** : la même version mesurée deux fois ; la bonne réponse est « aucune régression ».
- **Validation** : part des conclusions de l'IA acceptées par les étudiants (onglet Validation du tableau de bord).
""")

st.subheader("Ce que montrent les mesures")
st.markdown("""
- **Détecter** : l'IA trouve les régressions nettes, et en plus des écarts petits mais très significatifs
  qu'une règle à seuils fixes ignore ; le **garde-fou** empêche qu'un oubli de l'IA passe inaperçu.
- **Fausses alertes** : la même consigne qui lui fait trouver les petits écarts la rend sensible au bruit
  de la machine (vu en CI et en test A/A) : compromis entre rappel et précision.
- **Chiffres** : quand Python calcule tout, l'IA n'invente pas de nombres.
- **Causes** : sans voir le code, l'IA propose des hypothèses, souvent fausses ; le contexte de
  l'application aide. D'où la **validation par les étudiants**, obligatoire avant toute décision.
""")

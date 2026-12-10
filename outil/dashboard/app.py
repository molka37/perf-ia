"""
Tableau de bord des résultats de performance et de l'évaluation de l'IA.

  streamlit run outil/dashboard/app.py

Il lit les fichiers d'un dossier de résultats (par défaut resultats/dernier/) :
  v1.jtl, v2.jtl, summary.json, baseline.json, ai_analysis.json, rapport_ia.md,
  evaluation.json (+ les fichiers aa_* pour le test A/A).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import argparse
import sys

ROOT = Path(__file__).resolve().parent.parent      # dossier outil/
REPO = ROOT.parent
# Dossier des résultats : streamlit run outil/dashboard/app.py -- --results resultats/mon_dossier
_p = argparse.ArgumentParser(add_help=False)
_p.add_argument("--results", default=str(REPO / "resultats" / "dernier"))
_args, _ = _p.parse_known_args(sys.argv[1:])
RES_ARG = Path(_args.results)
if not RES_ARG.is_absolute():
    RES_ARG = RES_ARG.resolve() if RES_ARG.resolve().exists() else REPO / RES_ARG

# Palette (couleurs de série validées daltonisme ; statuts toujours accompagnés d'icône + texte)
C_V1, C_V2 = "#2a78d6", "#eb6834"
STATUS = {"ok": ("#0ca30c", "✅"), "critique": ("#d03b3b", "⛔"),
          "majeure": ("#ec835a", "🔶"), "mineure": ("#fab219", "⚠️")}
TEXT2, GRID = "#52514e", "#e8e7e3"

st.set_page_config(page_title="Analyse de performance v1 → v2", page_icon="📈", layout="wide")
if not globals().get("CONNEXION_FAITE"):   # lancé seul, hors de l'interface de démo
    sys.path.insert(0, str(ROOT))
    from auth import exiger_connexion
    exiger_connexion()


def dossiers_resultats():
    """Dossiers d'expériences (contenant summary.json), du plus récent au plus ancien."""
    base = REPO / "resultats"
    ds = [d for d in base.iterdir() if d.is_dir() and (d / "summary.json").exists()] if base.exists() else []
    ds = sorted(ds, key=lambda d: (d / "summary.json").stat().st_mtime, reverse=True)
    if RES_ARG.resolve() not in [d.resolve() for d in ds] and (RES_ARG / "summary.json").exists():
        ds.insert(0, RES_ARG)
    return ds


# Choix de l'expérience affichée (le lanceur de l'interface de démo peut en imposer une)
_ds = dossiers_resultats()
_noms = [d.name for d in _ds]
_voulu = Path(st.session_state.get("results_dir", RES_ARG)).name
if _noms:
    RES = _ds[_noms.index(_voulu)] if _voulu in _noms else _ds[0]
    _choix = st.sidebar.selectbox("Expérience affichée", _noms, index=_noms.index(RES.name),
                                  help="Dossiers de resultats/ qui contiennent une analyse")
    RES = _ds[_noms.index(_choix)]
    st.session_state["results_dir"] = str(RES)
else:
    RES = RES_ARG
st.markdown("""
<style>
  .block-container {padding-top: 2rem; max-width: 1300px;}
  .verdict {border-radius: 10px; padding: 14px 18px; margin: 6px 0 18px 0; font-size: 1.05rem;
            border: 1px solid #e3e2de; background: #fcfcfb;}
  .verdict b {font-size: 1.15rem;}
  .kpi {border: 1px solid #e3e2de; border-radius: 10px; padding: 12px 14px; background: #fcfcfb; height: 100%;}
  .kpi .lbl {color: #52514e; font-size: .82rem;}
  .kpi .val {font-size: 1.45rem; font-weight: 600; color: #0b0b0b; line-height: 1.3;}
  .kpi .sub {font-size: .85rem; color: #52514e;}
  .tag {display:inline-block; padding: 1px 8px; border-radius: 999px; font-size: .8rem;
        border: 1px solid currentColor; font-weight: 600;}
</style>""", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Chargement
# --------------------------------------------------------------------------- #
def jload(name):
    p = RES / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


@st.cache_data
def load_jtl(path: str, mtime: float) -> pd.DataFrame:
    df = pd.read_csv(path, usecols=["timeStamp", "elapsed", "label", "success", "responseCode"])
    df["success"] = df["success"].astype(str).str.lower() == "true"
    df["t_s"] = (df["timeStamp"] - df["timeStamp"].min()) / 1000
    return df


def jtl(name):
    p = RES / name
    return load_jtl(str(p), p.stat().st_mtime) if p.exists() else None


def base_layout(fig, height=380, ytitle=None, xtitle=None):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="#fcfcfb",
        paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#0b0b0b", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=13), barcornerradius=4, bargap=0.25,
        bargroupgap=0.08)
    fig.update_xaxes(showgrid=False, linecolor=GRID, title=xtitle, color=TEXT2)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, title=ytitle, color=TEXT2)
    return fig


def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="kpi"><div class="lbl">{label}</div><div class="val">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def tag(sev):
    color, icon = STATUS.get(sev, ("#52514e", "•"))
    return f'<span class="tag" style="color:{color}">{icon} {sev}</span>'


def fmt_var(v, unit="%"):
    if v is None:
        return "–"
    return f"{v:+.1f} {unit}"


# --------------------------------------------------------------------------- #
# Barre latérale
# --------------------------------------------------------------------------- #
choices = ["v1 → v2 (référence → nouvelle version)"]
if (RES / "aa_summary.json").exists():
    choices.append("Test A/A (v1 → v1)")
mode = st.sidebar.radio("Comparaison affichée", choices)
AA = mode.startswith("Test A/A")
pre = "aa_" if AA else ""
f2 = "v1_bis.jtl" if AA else "v2.jtl"
lbl2 = "v1 (2e passage)" if AA else "v2"

summary, rules = jload(f"{pre}summary.json"), jload(f"{pre}baseline.json")
ai, evaluation = jload(f"{pre}ai_analysis.json"), jload(f"{pre}evaluation.json")
report = (RES / f"{pre}rapport_ia.md").read_text(encoding="utf-8") if (RES / f"{pre}rapport_ia.md").exists() else None
d1, d2 = jtl("v1.jtl"), jtl(f2)

if summary is None or d1 is None or d2 is None:
    st.title("Analyse de performance")
    st.warning(f"Aucun résultat trouvé dans {RES}. Lancez d'abord `python outil/run_pipeline.py` "
               "ou `python outil/perf_ia.py compare ...`"
               + ("  avec l'option `--aa`" if AA else ""))
    st.stop()

st.sidebar.markdown("---")
st.sidebar.caption(f"Dossier : `{RES.name}/`  ·  v1 = référence, v2 = nouvelle version")
_commits = jload("versions.json") or jload("commits.json")
if _commits:
    st.sidebar.markdown(f"**v1** : `{_commits['v1']['sha']}` {_commits['v1']['message']}  \n"
                        f"**v2** : `{_commits['v2']['sha']}` {_commits['v2']['message']}")
st.sidebar.caption(f"Modèle IA : **{ai['_meta']['modele']}**" if ai else "Modèle IA : aucune analyse")
if ai and "mock" in str(ai["_meta"]["modele"]).lower():
    st.sidebar.warning("Analyse produite par le serveur **MOCK** de test, pas par un vrai LLM.")

# --------------------------------------------------------------------------- #
# En-tête : verdict + indicateurs
# --------------------------------------------------------------------------- #
st.title(f"Analyse de performance : v1 → {lbl2}")
g = summary["global"]

verdict_ai = ai["verdict"] if ai else None
verdict_rule = rules["verdict"]
ref_verdict = verdict_ai or verdict_rule
if ref_verdict == "INCONCLUSIF":
    color, icon = STATUS["mineure"]
    n = len(ai["regressions"])
    msg = (f"{icon} <b>Résultat inconclusif</b> (selon l'IA) : les mesures semblent perturbées par "
           f"l'environnement de test. Il faut relancer le test de charge avant de conclure."
           + (f" {n} endpoint(s) se dégradent malgré tout plus que les autres." if n else ""))
elif ref_verdict == "REGRESSION":
    n = len((ai or rules)["regressions"])
    worst = "critique" if any(r["severite"] == "critique" for r in (ai or rules)["regressions"]) else "majeure"
    color, icon = STATUS[worst]
    source = "selon l'IA" if ai else "selon le détecteur sans IA"
    msg = (f"{icon} <b>Régression détectée</b> : {n} problème(s) trouvé(s) "
           f"({source}). "
           f"La version {lbl2} ne devrait pas être livrée en l'état.")
else:
    color, icon = STATUS["ok"]
    msg = f"{icon} <b>Aucune régression</b> : la version {lbl2} se comporte comme la v1."
st.markdown(f'<div class="verdict" style="border-left: 6px solid {color}">{msg}</div>',
            unsafe_allow_html=True)

c = st.columns(5)
kpi(c[0], "Requêtes envoyées", f"{g['v1']['requetes']:,} / {g['v2']['requetes']:,}".replace(",", " "),
    f"v1 / {lbl2}")
kpi(c[1], "p95 global (ms)", f"{g['v1']['p95_ms']:.0f} → {g['v2']['p95_ms']:.0f}",
    fmt_var(g["variation_pct"]["p95"]))
kpi(c[2], "Débit (requêtes/s)", f"{g['v1']['debit_rps']:.0f} → {g['v2']['debit_rps']:.0f}",
    fmt_var(g["variation_pct"]["debit"]))
kpi(c[3], "Taux d'erreur (%)", f"{g['v1']['taux_erreur_pct']:.2f} → {g['v2']['taux_erreur_pct']:.2f}",
    fmt_var(g["variation_erreurs_points"], "pts"))
kpi(c[4], "Régressions détectées",
    f"{len(ai['regressions']) if ai else '–'} IA · {len(rules['regressions'])} règle",
    "IA · détecteur sans IA")
st.write("")

tabs = st.tabs(["📊 Par endpoint", "📈 Distribution", "⏱️ Dans le temps",
                "🤖 Rapport de l'IA", "🧪 Évaluation de l'IA", "✅ Validation par les étudiants"])

# --------------------------------------------------------------------------- #
# 1. Par endpoint
# --------------------------------------------------------------------------- #
eps = summary["endpoints"]
with tabs[0]:
    left, right = st.columns([3, 2])
    metric = left.segmented_control("Percentile", ["p50", "p90", "p95", "p99"], default="p95") or "p95"
    scale = right.segmented_control("Échelle", ["linéaire", "logarithmique"], default="linéaire") or "linéaire"
    order = sorted(eps, key=lambda e: e["v2"][f"{metric}_ms"] / max(e["v1"][f"{metric}_ms"], 0.1))
    names = [e["endpoint"] for e in order]
    fig = go.Figure()
    for lab, key_, col in [(lbl2, "v2", C_V2), ("v1", "v1", C_V1)]:
        vals = [e[key_][f"{metric}_ms"] for e in order]
        fig.add_bar(y=names, x=vals, name=lab, orientation="h", marker_color=col,
                    customdata=[[e["variation_pct"][metric]] for e in order],
                    hovertemplate=f"<b>%{{y}}</b><br>{lab} {metric} : %{{x:.1f}} ms"
                                  "<br>variation : %{customdata[0]:+.1f} %<extra></extra>")
    fig.update_layout(barmode="group", legend_traceorder="reversed")
    base_layout(fig, height=440, xtitle=f"{metric} (ms)")
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    if scale == "logarithmique":
        fig.update_xaxes(type="log")
    st.plotly_chart(fig, width="stretch")
    st.caption("Endpoints triés par rapport v2 / v1 : les plus dégradés en haut. "
               "Passez la souris sur une barre pour voir la variation.")

    detected_ai = {(r["endpoint"], r["type"]) for r in (ai or {}).get("regressions", [])}
    detected_rule = {(r["endpoint"], r["type"]) for r in rules["regressions"]}
    rows = []
    for e in eps:
        t = e["tests_statistiques"]
        rows.append({
            "Endpoint": e["endpoint"],
            "p50 v1": e["v1"]["p50_ms"], "p50 v2": e["v2"]["p50_ms"],
            "p95 v1": e["v1"]["p95_ms"], "p95 v2": e["v2"]["p95_ms"],
            "Δ p95 %": e["variation_pct"]["p95"],
            "p99 v1": e["v1"]["p99_ms"], "p99 v2": e["v2"]["p99_ms"],
            "Δ p99 %": e["variation_pct"]["p99"],
            "Erreurs v2 %": e["v2"]["taux_erreur_pct"],
            "p-value (Mann-Whitney)": t["mann_whitney_p_value"],
            "Détecté IA": " + ".join(ty for (ep, ty) in detected_ai if ep == e["endpoint"]) or "–",
            "Détecté règle": " + ".join(ty for (ep, ty) in detected_rule if ep == e["endpoint"]) or "–",
        })
    df = pd.DataFrame(rows)

    def color_delta(v):
        if not isinstance(v, (int, float)) or pd.isna(v):
            return ""
        if v >= 100:
            return "background-color:#f6d5d5"
        if v >= 25:
            return "background-color:#fbe3d9"
        if v >= 10:
            return "background-color:#fdf0cc"
        return ""

    st.dataframe(df.style.map(color_delta, subset=["Δ p95 %", "Δ p99 %"])
                 .map(lambda v: "background-color:#f6d5d5" if isinstance(v, float) and v >= 0.5 else "",
                      subset=["Erreurs v2 %"])
                 .format({c: "{:.1f}" for c in df.columns if c.startswith(("p5", "p9", "Δ"))}
                         | {"Erreurs v2 %": "{:.2f}", "p-value (Mann-Whitney)": "{:.2g}"}),
                 width="stretch", hide_index=True)
    st.caption("Couleurs : jaune ≥ +10 %, orange ≥ +25 %, rouge ≥ +100 %. "
               "Une p-value < 0,01 signifie que l'écart n'est probablement pas dû au hasard.")

# --------------------------------------------------------------------------- #
# 2. Distribution
# --------------------------------------------------------------------------- #
with tabs[1]:
    _noms_ep = [e["endpoint"] for e in eps]
    _avec_donnees = [n for n in _noms_ep
                     if ((d1.label == n) & d1.success).any() and ((d2.label == n) & d2.success).any()]
    ep = st.selectbox("Endpoint", _noms_ep, index=_noms_ep.index(_avec_donnees[0]) if _avec_donnees else 0)
    x1 = d1.loc[(d1.label == ep) & d1.success, "elapsed"].to_numpy()
    x2 = d2.loc[(d2.label == ep) & d2.success, "elapsed"].to_numpy()
    if x1.size == 0 or x2.size == 0:
        _vide = [n for n, x in (("v1", x1), (lbl2, x2)) if x.size == 0]
        st.warning(f"« {ep} » : aucune requête réussie dans {' ni dans '.join(_vide)} (requêtes au total : "
                   f"v1 = {int((d1.label == ep).sum())}, {lbl2} = {int((d2.label == ep).sum())}). "
                   "La courbe ne peut pas être tracée. Soit toutes les requêtes de cet endpoint ont échoué "
                   "(voir le taux d'erreurs dans l'onglet de comparaison), soit son nom dans le .jtl ne "
                   "correspond pas à summary.json (fichiers issus de deux mesures différentes ?).")
    else:
        qs = np.concatenate([np.arange(50, 90, 1), np.arange(90, 99.9, 0.1), [99.9]])
        a, b = st.columns(2)
        fig = go.Figure()
        for lab, x, col in [("v1", x1, C_V1), (lbl2, x2, C_V2)]:
            fig.add_scatter(x=qs, y=np.percentile(x, qs), name=lab, mode="lines",
                            line=dict(color=col, width=2),
                            hovertemplate=f"{lab} : p%{{x:.1f}} = %{{y:.0f}} ms<extra></extra>")
        for q in (50, 95, 99):
            fig.add_vline(x=q, line=dict(color=GRID, width=1, dash="dot"),
                          annotation_text=f"p{q}", annotation_position="top", annotation_font_color=TEXT2)
        fig.update_layout(hovermode="x unified")
        base_layout(fig, xtitle="percentile", ytitle="temps de réponse (ms, échelle log)")
        fig.update_yaxes(type="log", tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000])
        a.markdown("**Courbe des percentiles (p50 → p99,9)**")
        a.plotly_chart(fig, width="stretch")
        a.caption("Si les deux courbes se séparent seulement à droite, la régression touche la "
                  "« queue » (p99) : la plupart des utilisateurs ne voient rien, quelques-uns attendent beaucoup.")

        cap = max(float(np.percentile(np.concatenate([x1, x2]), 97)), 5.0)
        over1, over2 = int((x1 > cap).sum()), int((x2 > cap).sum())
        fig = go.Figure()
        for lab, x, col in [("v1", x1, C_V1), (lbl2, x2, C_V2)]:
            fig.add_histogram(x=x[x <= cap], name=lab, marker_color=col, 
                              histnorm="percent", xbins=dict(start=-0.5, end=cap + 0.5,
                                                             size=max(1.0, round(cap / 40))),
                              hovertemplate=f"{lab} : %{{x}} ms → %{{y:.1f}} %<extra></extra>")
        fig.update_layout(barmode="group", bargap=0.15, bargroupgap=0.05)
        base_layout(fig, xtitle="temps de réponse (ms)", ytitle="% des requêtes")
        b.markdown("**Répartition des temps de réponse**")
        b.plotly_chart(fig, width="stretch")
        b.caption(f"Zoom sur le « corps » de la distribution (≤ {cap:.0f} ms). Au-delà : "
                  f"{over1} requêtes v1 ({100 * over1 / max(len(x1), 1):.1f} %) et "
                  f"{over2} requêtes {lbl2} ({100 * over2 / max(len(x2), 1):.1f} %).")

# --------------------------------------------------------------------------- #
# 3. Dans le temps
# --------------------------------------------------------------------------- #
with tabs[2]:
    ep_t = st.selectbox("Endpoint ", ["Tous"] + [e["endpoint"] for e in eps])
    win = st.slider("Fenêtre (secondes)", 2, 15, 5)

    def series(d):
        d = d if ep_t == "Tous" else d[d.label == ep_t]
        grp = d.groupby((d.t_s // win) * win)
        return pd.DataFrame({"p95": grp["elapsed"].quantile(0.95), "rps": grp.size() / win,
                             "err": 100 * (1 - grp["success"].mean())}).reset_index()

    s1, s2 = series(d1), series(d2)
    for title, col_, unit, fmt in [("Temps de réponse p95", "p95", "ms", ".0f"),
                                   ("Débit", "rps", "req/s", ".1f"),
                                   ("Taux d'erreur", "err", "%", ".2f")]:
        fig = go.Figure()
        for lab, s, color in [("v1", s1, C_V1), (lbl2, s2, C_V2)]:
            fig.add_scatter(x=s["t_s"], y=s[col_], name=lab, mode="lines+markers",
                            line=dict(color=color, width=2), marker=dict(size=8),
                            hovertemplate=f"{lab} : %{{y:{fmt}}} {unit}<extra></extra>")
        fig.update_layout(hovermode="x unified")
        base_layout(fig, height=260, xtitle="secondes depuis le début du test", ytitle=unit)
        st.markdown(f"**{title}** ({unit}, par fenêtre de {win} s)")
        st.plotly_chart(fig, width="stretch")
    st.caption("La montée en charge (début du test) est visible à gauche ; les 5 premières secondes "
               "sont exclues des calculs du résumé.")

# --------------------------------------------------------------------------- #
# 4. Rapport de l'IA
# --------------------------------------------------------------------------- #
with tabs[3]:
    if not ai:
        st.info("Pas encore d'analyse IA. Configurez votre modèle (voir README) puis lancez "
                "`python outil/ai/agent.py`.")
    else:
        m = ai["_meta"]
        st.caption(f"Modèle : **{m['modele']}** ({m['fournisseur']}) · "
                   f"{m['tentatives']} tentative(s) pour obtenir un JSON valide")
        st.markdown(f"> {ai.get('resume', '')}")
        if ai["regressions"]:
            html = ("<table style='width:100%;border-collapse:collapse'><tr style='text-align:left;"
                    "border-bottom:1px solid #e3e2de'><th>Endpoint</th><th>Type</th><th>Métrique</th>"
                    "<th>v1</th><th>v2</th><th>Variation</th><th>Sévérité</th><th>Cause probable</th></tr>")
            for r in ai["regressions"]:
                unit = "pts" if r["type"] == "erreurs" else "%"
                html += (f"<tr style='border-bottom:1px solid #f0efec'><td><code>{r['endpoint']}</code></td>"
                         f"<td>{r['type']}</td><td>{r['metrique']}</td><td>{r['valeur_v1']}</td>"
                         f"<td>{r['valeur_v2']}</td><td>{r['variation_pct']:+} {unit}</td>"
                         f"<td>{tag(r['severite'])}</td><td>{r.get('cause_probable', '')}"
                         f"{' <b>[ajouté par le garde-fou]</b>' if r.get('source') == 'garde-fou' else ''}</td></tr>")
            st.markdown(html + "</table>", unsafe_allow_html=True)
        if ai.get("goulots"):
            st.markdown(f"**Goulots d'étranglement de la {lbl2} selon l'IA**")
            st.dataframe(pd.DataFrame([{"Endpoint": g_.get("endpoint"), "Pourquoi": g_.get("description"),
                                        "Métrique": g_.get("metrique"), "Valeur": g_.get("valeur")}
                                       for g_ in ai["goulots"]]), width="stretch", hide_index=True)
        st.markdown("---")
        if report:
            with st.expander("📄 Rapport complet rédigé par l'IA", expanded=True):
                st.markdown(report)
            st.download_button("Télécharger le rapport (.md)", report, file_name="rapport_ia.md")

# --------------------------------------------------------------------------- #
# 6. Validation par les étudiants (demandée par le sujet : « les conclusions de l'IA
#    sont validées par les étudiants »). Fonctionne aussi sans vérité terrain.
# --------------------------------------------------------------------------- #
with tabs[5]:
    if not ai:
        st.info("Pas encore d'analyse IA à valider.")
    else:
        st.markdown("Chaque **conclusion de l'IA** est relue par un étudiant, qui l'**accepte** ou la "
                    "**rejette** en s'aidant des chiffres (onglets précédents), du rapport JMeter et du code. "
                    "Le taux de conclusions acceptées est une métrique de confiance dans l'IA.")
        val_path = RES / f"{pre}validation_humaine.json"
        saved = json.loads(val_path.read_text(encoding="utf-8")) if val_path.exists() else {}
        old = {c_["id"]: c_ for c_ in saved.get("conclusions", [])} if isinstance(saved, dict) else {}
        rule_regs = {(r["endpoint"], r["type"]) for r in rules["regressions"]}
        rule_goul = {g_["endpoint"] for g_ in (rules.get("goulots") or [])}
        rows = [{"id": "verdict", "Conclusion de l'IA": f"Verdict : {ai['verdict']}",
                 "Preuve donnée par l'IA": ai.get("resume", ""),
                 "Avis de la règle sans IA": f"verdict {rules['verdict']}"}]
        for r in ai["regressions"]:
            unit = "pts" if r["type"] == "erreurs" else "%"
            rows.append({"id": f"regression|{r['endpoint']}|{r['type']}",
                         "Conclusion de l'IA": f"Régression ({r['type']}, {r['severite']}) : {r['endpoint']}",
                         "Preuve donnée par l'IA": f"{r['metrique']} {r['valeur_v1']} → {r['valeur_v2']} "
                                                   f"({r['variation_pct']:+} {unit}). {r.get('preuve', '')}",
                         "Avis de la règle sans IA": "aussi détectée" if (r["endpoint"], r["type"]) in rule_regs
                                                     else "non détectée"})
            rows.append({"id": f"cause|{r['endpoint']}|{r['type']}",
                         "Conclusion de l'IA": f"Cause probable ({r['endpoint']}) : {r.get('cause_probable', '')}",
                         "Preuve donnée par l'IA": "hypothèse (l'IA ne voit pas le code)",
                         "Avis de la règle sans IA": "–"})
        for g_ in ai.get("goulots", []):
            rows.append({"id": f"goulot|{g_.get('endpoint')}",
                         "Conclusion de l'IA": f"Goulot d'étranglement : {g_.get('endpoint')}",
                         "Preuve donnée par l'IA": f"{g_.get('description', '')} ({g_.get('metrique')} = {g_.get('valeur')})",
                         "Avis de la règle sans IA": "aussi goulot" if g_.get("endpoint") in rule_goul else "pas goulot"})
        CHOIX = ["à valider", "✅ acceptée", "❌ rejetée"]
        vdf = pd.DataFrame(rows)
        vdf["Décision de l'étudiant"] = [old.get(i, {}).get("decision", "à valider") for i in vdf["id"]]
        vdf["Commentaire"] = [old.get(i, {}).get("commentaire", "") for i in vdf["id"]]
        validateur = st.text_input("Validé par", saved.get("validateur", "") if isinstance(saved, dict) else "")
        edited = st.data_editor(
            vdf, width="stretch", hide_index=True, column_order=[c_ for c_ in vdf.columns if c_ != "id"],
            disabled=["Conclusion de l'IA", "Preuve donnée par l'IA", "Avis de la règle sans IA"],
            column_config={"Décision de l'étudiant": st.column_config.SelectboxColumn(options=CHOIX, required=True),
                           "Commentaire": st.column_config.TextColumn(width="medium")})
        livrer = st.radio(f"Décision finale de l'équipe : livrer la {lbl2} ?",
                          ["à décider", "oui", "non", "relancer le test"], horizontal=True,
                          index=["à décider", "oui", "non", "relancer le test"].index(
                              saved.get("decision_livraison", "à décider") if isinstance(saved, dict) else "à décider"))
        done = edited[edited["Décision de l'étudiant"] != "à valider"]
        acc = int((done["Décision de l'étudiant"] == "✅ acceptée").sum())
        c = st.columns(3)
        kpi(c[0], "Conclusions relues", f"{len(done)} / {len(edited)}")
        kpi(c[1], "Acceptées", f"{acc / len(done):.0%}" if len(done) else "–", "parmi les conclusions relues")
        kpi(c[2], "Rejetées", f"{len(done) - acc}", "erreurs de l'IA trouvées par l'étudiant")
        if st.button("💾 Enregistrer la validation"):
            from datetime import datetime
            out = {"validateur": validateur, "date": datetime.now().isoformat(timespec="minutes"),
                   "decision_livraison": livrer,
                   "conclusions": [{"id": row["id"], "conclusion": row["Conclusion de l'IA"],
                                    "decision": row["Décision de l'étudiant"], "commentaire": row["Commentaire"]}
                                   for _, row in edited.iterrows()],
                   "taux_acceptees": round(acc / len(done), 3) if len(done) else None,
                   "relues": int(len(done)), "total": int(len(edited))}
            val_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
            st.success(f"Enregistré dans {RES.name}/{val_path.name} : {acc} acceptée(s) sur {len(done)} relue(s).")

# --------------------------------------------------------------------------- #
# 5. Évaluation de l'IA
# --------------------------------------------------------------------------- #
with tabs[4]:
    if not evaluation:
        st.info("Lancez `python outil/evaluation/evaluate.py`.")
        st.stop()
    if AA:
        st.markdown("**Test A/A** : la v1 est comparée à elle-même. Il n'existe **aucune** régression ; "
                    "toute alerte est donc une **fausse alerte**. Ce test mesure la résistance au bruit.")
    else:
        st.markdown("Le diagnostic est comparé à la **vérité terrain** (les régressions injectées "
                    "volontairement dans la v2) et au **détecteur sans IA** (règle statistique fixe).")
    det = [("Détecteur sans IA", evaluation["sans_ia"])]
    if "ia" in evaluation:
        det.append(("IA", evaluation["ia"]))

    c = st.columns(4)
    if "ia" in evaluation:
        e = evaluation["ia"]
        kpi(c[0], "Précision IA", f"{e['precision']:.0%}", "régressions signalées qui sont vraies")
        kpi(c[1], "Rappel IA", f"{e['rappel']:.0%}", "vraies régressions retrouvées")
        cj = evaluation.get("chiffres_json", {}).get("taux_corrects")
        kpi(c[2], "Chiffres exacts (JSON)", f"{cj:.0%}" if cj is not None else "–",
            "valeurs recopiées sans erreur")
        rm = evaluation.get("rapport_markdown", {})
        kpi(c[3], "Chiffres inventés (rapport)",
            f"{len(rm.get('nombres_introuvables', []))} / {rm.get('nombres_verifies', 0)}",
            "nombres absents des données réelles")
    st.write("")

    left, right = st.columns([2, 3])
    fig = go.Figure()
    for name, s_, col in [("Détecteur sans IA", evaluation["sans_ia"], "#6250d6"),
                          ("IA", evaluation.get("ia"), "#1baf7a")]:
        if s_ is None:
            continue
        fig.add_bar(x=["Précision", "Rappel", "F1"], y=[s_["precision"], s_["rappel"], s_["f1"]],
                    name=name, marker_color=col, text=[f"{v:.0%}" for v in (s_["precision"], s_["rappel"], s_["f1"])],
                    textposition="outside", hovertemplate=f"{name} : %{{y:.0%}}<extra></extra>")
    fig.update_layout(barmode="group")
    base_layout(fig, height=320)
    fig.update_yaxes(range=[0, 1.15], tickformat=".0%")
    left.markdown("**IA contre détecteur sans IA**")
    left.plotly_chart(fig, width="stretch")

    truth = evaluation["verite_terrain"]
    rows = []
    for t in truth:
        k = f"{t['endpoint'].lower()} | {t['type']}"
        rows.append({"Régression injectée": f"{t['id']} · {t['endpoint']}", "Type": t["type"],
                     "Trouvée par la règle": "✅ oui" if k in evaluation["sans_ia"]["vrais_positifs"] else "❌ non",
                     "Trouvée par l'IA": ("✅ oui" if k in evaluation["ia"]["vrais_positifs"] else "❌ non")
                     if "ia" in evaluation else "–"})
    for name, s_ in det:
        real_names = {e["endpoint"].lower(): e["endpoint"] for e in eps}
        for fp in s_["faux_positifs"]:
            rows.append({"Régression injectée": f"(fausse alerte) {real_names.get(fp.split(' | ')[0], fp.split(' | ')[0])}",
                         "Type": fp.split(" | ")[1],
                         "Trouvée par la règle": "⚠️ fausse alerte" if name.startswith("Détecteur") else "",
                         "Trouvée par l'IA": "⚠️ fausse alerte" if name == "IA" else ""})
    right.markdown("**Détail par régression**")
    if rows:
        right.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    else:
        right.success("Aucune régression à trouver et aucune fausse alerte.")

    if "chiffres_json" in evaluation:
        st.markdown("**Vérification des chiffres cités par l'IA** (comparés au calcul pandas)")
        ch = pd.DataFrame(evaluation["chiffres_json"]["details"])
        if len(ch):
            ch["correct"] = ch["correct"].map({True: "✅", False: "❌ halluciné"})
            st.dataframe(ch, width="stretch", hide_index=True)
        rmd = evaluation.get("rapport_markdown", {})
        if rmd.get("nombres_introuvables"):
            st.error("Nombres du rapport introuvables dans les données (hallucinations) : "
                     + ", ".join(rmd["nombres_introuvables"]))
        if rmd.get("nombres_calcules_exacts"):
            st.warning("Nombres calculés par l'IA (interdit par le prompt) mais exacts : "
                       + ", ".join(rmd["nombres_calcules_exacts"]))
        if rmd.get("seuils_cites"):
            st.info("Seuils du prompt cités dans le rapport : " + ", ".join(rmd["seuils_cites"]))

    if "goulots" in evaluation:
        gq = evaluation["goulots"]
        st.markdown(f"**Goulots d'étranglement** : ceux cités par l'IA, comparés aux goulots de référence "
                    f"calculés sans IA (endpoint qui consomme une part disproportionnée du temps total, "
                    f"nettement plus lent que les autres, ou qui échoue souvent)")
        c = st.columns(3)
        kpi(c[0], "Précision (goulots)", f"{gq['precision']:.0%}", "goulots cités qui sont confirmés")
        kpi(c[1], "Rappel (goulots)", f"{gq['rappel']:.0%}", "goulots de référence retrouvés")
        kpi(c[2], "F1 (goulots)", f"{gq['f1']:.0%}")
        ref_rows = {g_["endpoint"]: g_ for g_ in (rules.get("goulots") or [])}
        allg = list(dict.fromkeys(gq["reference"] + [x for x in gq["ia"] if x]))
        st.dataframe(pd.DataFrame([{
            "Endpoint": n_,
            "Goulot de référence (sans IA)": "✅ oui" if n_ in gq["reference"] else "non",
            "Cité par l'IA": "✅ oui" if n_ in gq["ia"] else "❌ non",
            "Raisons (règle)": " ; ".join(ref_rows[n_]["raisons"]) if n_ in ref_rows else ""}
            for n_ in allg]), width="stretch", hide_index=True)

    if "cout" in evaluation:
        co = evaluation["cout"]
        st.markdown("**Coût de l'IA**")
        c = st.columns(4)
        kpi(c[0], "Durée totale", f"{co.get('duree_s', 0):.1f} s")
        kpi(c[1], "Tokens envoyés", f"{co.get('tokens_entree') or 0:,}".replace(",", " "))
        kpi(c[2], "Tokens reçus", f"{co.get('tokens_sortie') or 0:,}".replace(",", " "))
        kpi(c[3], "Tentatives (JSON)", co.get("tentatives_analyste", "–"))
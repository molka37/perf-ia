"""Page « Applications testées » : plans JMeter, configuration, vérité terrain et code modifié."""
import difflib
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import streamlit as st

from commun import NOMS_APPS, REPO, applications, git, prefs, save_prefs, style

style()
st.title("Applications testées")
st.caption("Chaque application a un plan de test JMeter (.jmx) et un fichier perf-ia.json qui dit comment "
           "la démarrer. L'outil lui-même ne contient aucun code propre à une application.")


def plan_jmeter(path: Path):
    """Lit un plan .jmx : part du trafic de chaque requête (Random Controllers imbriqués)."""
    root = ET.parse(path).getroot()

    def prop(e, name):
        for c in e:
            if c.get("name") == name:
                return c.text or ""
        return ""

    def enfants(ht):
        kids, out, i = list(ht), [], 0
        while i < len(kids):
            el = kids[i]
            sub = kids[i + 1] if i + 1 < len(kids) and kids[i + 1].tag == "hashTree" else None
            if el.tag == "HTTPSamplerProxy":
                out.append(("s", (el.get("testname"), prop(el, "HTTPSampler.method"), prop(el, "HTTPSampler.path"))))
            elif el.tag == "RandomController" and sub is not None:
                out.append(("r", enfants(sub)))
            i += 2 if sub is not None else 1
        return out

    def trouver(ht):
        kids = list(ht)
        for i, el in enumerate(kids):
            if el.tag == "RandomController":
                return enfants(kids[i + 1])
            if el.tag == "hashTree":
                r = trouver(el)
                if r:
                    return r
        return []

    parts = {}

    def parcourir(noeuds, poids):
        for kind, val in noeuds:
            if kind == "r":
                parcourir(val, poids / len(noeuds))
            else:
                label, meth, chemin = val
                p = parts.setdefault(label, {"part": 0.0, "chemins": []})
                p["part"] += poids / len(noeuds)
                if chemin not in p["chemins"]:
                    p["chemins"].append(chemin)

    parcourir(trouver(root), 1.0)
    timer = next(root.iter("UniformRandomTimer"), None)
    pause = (f"{int(prop(timer, 'ConstantTimer.delay'))} à "
             f"{int(prop(timer, 'ConstantTimer.delay')) + int(prop(timer, 'RandomTimer.range'))} ms"
             if timer is not None else "–")
    rows = [{"Requête (label JMeter)": k, "Part du trafic": f"{100 * v['part']:.0f} %",
             "Pages / URL": len(v["chemins"]),
             "Exemple": v["chemins"][0].replace("&amp;", "&")} for k, v in parts.items()]
    return pd.DataFrame(rows).sort_values("Requête (label JMeter)"), pause


ORDRE = ["bakerydemo", "shopapi", "bibliotheque", "petclinic"]
apps = sorted(applications(), key=lambda a: ORDRE.index(a["nom"]) if a["nom"] in ORDRE else 99)
tabs = st.tabs([NOMS_APPS.get(a["nom"], a["nom"]).split(" (")[0] for a in apps])
for tab, app in zip(tabs, apps):
    with tab:
        cfg, d = app["config"], app["dossier"]
        st.markdown(f"#### {NOMS_APPS.get(app['nom'], app['nom'])}")
        if app["contexte"]:
            with st.expander("Description de l'application (fichier contexte.md, donné à l'IA)", expanded=False):
                st.markdown(app["contexte"])

        plan = d / cfg.get("plan_jmeter", "")
        if plan.is_file():
            df, pause = plan_jmeter(plan)
            st.markdown(f"**Plan JMeter `{plan.name}`** : {len(df)} types de requêtes · "
                        f"{cfg.get('utilisateurs', '?')} utilisateurs virtuels · {cfg.get('duree_s', '?')} s · "
                        f"pause entre deux requêtes : {pause}")
            st.dataframe(df, hide_index=True, width="stretch")
        c1, c2 = st.columns(2)
        with c1.expander("Configuration perf-ia.json"):
            st.json(cfg)
        verite = app["verite"]
        with c2.expander("🔒 Vérité terrain (régressions connues, jamais montrées à l'IA)"):
            if verite:
                st.dataframe(pd.DataFrame(verite["regressions"]), hide_index=True, width="stretch")
                st.caption("Endpoints témoins (inchangés) : " + ", ".join(verite.get("endpoints_temoins", [])))
            else:
                st.write("Pas de vérité terrain : sur un vrai projet, les étudiants valident les conclusions.")

        # Ce qui change dans le code entre les deux versions
        if app["versions_dossiers"]:
            st.markdown("**Ce qui change dans le code entre v1 et v2**")
            for f in sorted((d / "v2").glob("*.py")):
                f1 = d / "v1" / f.name
                if f1.exists():
                    diff = "".join(difflib.unified_diff(
                        f1.read_text(encoding="utf-8").splitlines(True), f.read_text(encoding="utf-8").splitlines(True),
                        f"v1/{f.name}", f"v2/{f.name}", n=2))
                    with st.expander(f"Différences v1 → v2 : {f.name}"):
                        st.code(diff or "(identiques)", language="diff")

        if app["nom"] == "bakerydemo":
            st.markdown("**Le vrai projet GitHub et ses deux versions**")
            st.markdown(
                "Le script `preparer_bakerydemo.py` clone [wagtail/bakerydemo](https://github.com/wagtail/bakerydemo), "
                "se place sur un commit précis (**tag `perf-v1`**), puis ajoute **4 commits** de "
                "« nouvelle version » écrits comme de vrais commits de développeur (**tag `perf-v2`**). "
                "perf-ia compare ensuite ces deux commits.")
            clone = st.text_input("Dossier du clone Bakery Demo", prefs().get("bakery_clone", ""),
                                  placeholder=r"C:\projets\bakerydemo")
            if clone and clone != prefs().get("bakery_clone"):
                save_prefs(bakery_clone=clone)
            pret = bool(clone) and bool(git(clone, "tag", "--list", "perf-v2"))
            if clone and not pret:
                st.info("Ce dossier n'est pas encore préparé (pas de tag perf-v2).")
                if st.button("Préparer Bakery Demo maintenant (clonage, installation, commits)"):
                    cmd = [sys.executable, str(d / "preparer_bakerydemo.py"), clone]
                    with st.status("Préparation en cours…", expanded=True) as status:
                        boite, lignes = st.empty(), []
                        proc = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                text=True, encoding="utf-8", errors="replace")
                        for ligne in proc.stdout:
                            lignes.append(ligne)
                            boite.code("".join(lignes[-40:]))
                        ok = proc.wait() == 0
                        status.update(label="Préparation terminée" if ok else "Échec de la préparation",
                                      state="complete" if ok else "error")
                    if ok:
                        st.rerun()
            if pret:
                log = git(clone, "log", "--format=%h|%s|%an|%ad", "--date=short", "perf-v1~1..perf-v2")
                rows = [dict(zip(["Commit", "Message", "Auteur", "Date"], l.split("|", 3))) for l in log.splitlines()]
                for r in rows:
                    r["Version"] = ("perf-v1 (référence)" if git(clone, "rev-parse", "--short", "perf-v1") == r["Commit"]
                                    else "perf-v2" if git(clone, "rev-parse", "--short", "perf-v2") == r["Commit"] else "")
                st.dataframe(pd.DataFrame(rows)[["Version", "Commit", "Message", "Auteur", "Date"]],
                             hide_index=True, width="stretch")
                choix = st.selectbox("Voir le code modifié par un commit",
                                     [f"{r['Commit']}  {r['Message']}" for r in rows if not r["Version"].startswith("perf-v1")])
                if choix:
                    sha = choix.split()[0]
                    st.code(git(clone, "show", "--stat", "--format=%s%n", sha), language="text")
                    st.code(git(clone, "show", "--format=", sha), language="diff")

"""Page « Applications testées » : plans JMeter, configuration, vérité terrain et code modifié."""
import difflib
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import streamlit as st

from commun import (NOMS_APPS, REPO, applications, cloner_depot, creer_application, git, url_depot_valide, prefs, save_prefs, style,
                    verifier_application)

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


ORDRE = ["bakerydemo", "shopapi", "bibliotheque"]
apps = sorted(applications(), key=lambda a: ORDRE.index(a["nom"]) if a["nom"] in ORDRE else 99)
tabs = st.tabs([NOMS_APPS.get(a["nom"], a["nom"]).split(" (")[0] for a in apps] + ["➕ Ajouter une application"])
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


# --------------------------------------------------------------------------- #
# Ajouter une application : un formulaire crée projets-test/<nom>/ (rien à écrire à la main)
# --------------------------------------------------------------------------------------- #
with tabs[-1]:
    st.markdown("#### Ajouter une application à tester")
    st.caption("Déposez son plan de test JMeter (.jmx) et dites comment la démarrer : le dossier "
               "`projets-test/<nom>/` et son `perf-ia.json` sont créés pour vous. Le code de l'application "
               "est cloné depuis l'URL du dépôt Git si vous la donnez ; à l'étape de mesure (page 3), "
               "vous choisirez alors les deux commits à comparer (sinon : deux dossiers).")
    ajoutee = st.session_state.pop("app_ajoutee", None)
    if ajoutee:
        st.success(f"Application « {ajoutee} » ajoutée (dossier projets-test/{ajoutee}). "
                   "Elle a maintenant son onglet ici et figure dans la page de mesure.")
        st.page_link("mesure.py", label="Passer à la mesure avec JMeter", icon="⏱️")

    with st.form("ajout_app"):
        c1, c2 = st.columns(2)
        nom = c1.text_input("Nom de l'application", placeholder="ex. monapp",
                            help="Minuscules, chiffres, - et _ . C'est le nom du dossier créé dans projets-test/.")
        jmx = c2.file_uploader("Plan de test JMeter (.jmx)", type=["jmx"],
                               help="Il doit lire ${__P(host,localhost)} et ${__P(port,8001)} ; idéalement aussi "
                                    "users, ramp et duration.")
        depot_url = st.text_input("URL du dépôt Git de l'application", placeholder="https://github.com/utilisateur/monapp.git",
                                  help="Le dépôt est cloné pour vous dans un dossier voisin de perf-ia (depots/<nom>). "
                                       "À la page de mesure, il suffit alors de choisir les deux commits à comparer.")
        demarrage = st.text_input("Commande de démarrage", placeholder="{python} -m uvicorn main:app --port {port}",
                                  help="Lancée dans le dossier de l'application. {port} est remplacé par le port "
                                       "choisi par l'outil, {python} par l'interpréteur Python.")
        demarrage_win = st.text_input("Commande sous Windows (facultatif, seulement si elle diffère)",
                                      placeholder="mvnw.cmd -q spring-boot:run")
        c3, c4 = st.columns(2)
        verification = c3.text_input("Adresse de vérification", "/",
                                     help="L'outil attend que cette adresse réponde avant de lancer JMeter "
                                          "(ex. /health). Tout code HTTP convient, même 404.")
        attente = c4.number_input("Attente maximale du démarrage (s)", 10, 1800, 90, step=10,
                                  help="Mettre beaucoup plus pour Java/Spring (compilation au premier lancement).")
        c5, c6, c7 = st.columns(3)
        utilisateurs = c5.number_input("Utilisateurs virtuels", 1, 200, 10)
        montee = c6.number_input("Montée en charge (s)", 0, 120, 5)
        duree = c7.number_input("Durée du test (s)", 10, 1800, 60, step=10)
        with st.expander("Options avancées (facultatives)"):
            installation = st.text_input("Commande d'installation", placeholder="{python} -m pip install -r requirements.txt",
                                         help="Lancée dans le dossier de chaque version avant son démarrage.")
            preparation = st.text_area("Commandes de préparation (une par ligne)", height=80,
                                       placeholder="{python} manage.py migrate",
                                       help="Base de données, jeu de données… Lancées avant chaque démarrage.")
            env_txt = st.text_area("Variables d'environnement (une par ligne : NOM=valeur)", height=80,
                                   placeholder="SERVER_PORT={port}")
            dossier_app = st.text_input("Sous-dossier de l'application dans le dépôt",
                                        help="Seulement si l'application n'est pas à la racine du dépôt Git.")
            contexte = st.text_area("Description de l'application pour l'IA (contexte.md)", height=110,
                                    placeholder="Application : …(langage, framework, base de données, ce qu'elle fait, "
                                                "si le test ne fait que des lectures)")
            gt = st.file_uploader("Vérité terrain (JSON)", type=["json"],
                                  help="Régressions que vous avez injectées, pour noter l'IA. Même format que "
                                       "projets-test/shopapi/ground_truth.json. Sans elle, l'IA n'est pas évaluée.")
        envoyer = st.form_submit_button("Ajouter l'application", type="primary")

    if envoyer:
        nom = nom.strip()
        jmx_b = jmx.getvalue() if jmx else None
        gt_b = gt.getvalue() if gt else None
        erreurs, avertissements, labels = verifier_application(nom, jmx_b, demarrage, env_txt, installation,
                                                               preparation, gt_b)
        for e in erreurs:
            st.error(e)
        for w in avertissements:
            st.warning(w)
        if labels:
            st.caption(f"Plan lu : {len(labels)} type(s) de requête : " + ", ".join(labels))
        depot_url = depot_url.strip()
        if depot_url and not url_depot_valide(depot_url):
            erreurs.append("L'URL du dépôt doit commencer par https://, http://, ssh:// ou git@ (sans espace).")
            st.error(erreurs[-1])
        if not erreurs and depot_url:
            with st.spinner("Clonage du dépôt…"):
                ok_clone, chemin_clone, msg_clone = cloner_depot(nom, depot_url)
            if ok_clone:
                save_prefs(**{f"clone_{nom}": chemin_clone})
                st.info(f"Dépôt prêt dans {chemin_clone} ({msg_clone}).")
            else:
                erreurs.append(f"Clonage impossible : {msg_clone}")
                st.error(erreurs[-1])
        if not erreurs:
            creer_application(nom, jmx_b, depot_url=depot_url, demarrage=demarrage, demarrage_windows=demarrage_win,
                              verification=verification, attente=attente, utilisateurs=utilisateurs,
                              montee=montee, duree=duree, installation=installation, preparation=preparation,
                              env_txt=env_txt, dossier_app=dossier_app, contexte=contexte, gt=gt_b)
            st.session_state["app_ajoutee"] = nom
            st.rerun()
"""Page « 3. Mesurer avec JMeter » (phase 1) : un fichier .jtl par version."""
import sys
from pathlib import Path

import streamlit as st

from commun import (NOMS_APPS, cloner_depot, OUTIL, PROJETS, REPO, RESULTATS, applications, cmd_affichee, executer, git,
                    info_jtl, jload, prefs, save_prefs, style)

style()
st.title("Phase 1 : mesurer chaque version avec JMeter")
st.markdown("Pour chaque version : l'application est démarrée, **JMeter** joue le plan de test **.jmx** "
            "(des utilisateurs virtuels envoient de vraies requêtes), puis l'application est arrêtée. "
            "Résultat : **un fichier .jtl par version**. Le même .jmx est utilisé pour toutes les versions.")

# Toutes les applications de projets-test/ (un dossier avec perf-ia.json) : rien à écrire dans ce fichier
# pour en ajouter une.
ICONES = {"bakerydemo": "🥖", "shopapi": "🛒", "bibliotheque": "📚"}
ORDRE = list(ICONES)
liste = sorted(applications(), key=lambda a: ORDRE.index(a["nom"]) if a["nom"] in ORDRE else 99)
if not liste:
    st.warning("Aucune application : créez un dossier projets-test/<nom>/ contenant un perf-ia.json.")
    st.stop()
APPS = {a["nom"]: f"{ICONES.get(a['nom'], '🧪')} {NOMS_APPS.get(a['nom'], a['nom']).split(' (')[0]}" for a in liste}
app = st.radio("Application", list(APPS), format_func=APPS.get, horizontal=True)
cfg_path = PROJETS / app / "perf-ia.json"
cfg = jload(cfg_path) or {}
a_versions_dossiers = next(a for a in liste if a["nom"] == app)["versions_dossiers"]

# Les versions à mesurer : deux dossiers v1/ et v2/, ou deux commits d'un dépôt Git
mode_commits, clone, refs = False, "", {}
if a_versions_dossiers:
    d = PROJETS / app
    sources = {"v1": ["--dossier", str(d / "v1")], "v2": ["--dossier", str(d / "v2")],
               "v1_bis": ["--dossier", str(d / "v1")]}
    libelles = {"v1": f"dossier projets-test/{app}/v1", "v2": f"dossier projets-test/{app}/v2",
                "v1_bis": f"dossier projets-test/{app}/v1, une 2e fois"}
elif app == "bakerydemo":
    mode_commits = True
    clone = prefs().get("bakery_clone", "")
    if not (clone and git(clone, "tag", "--list", "perf-v2")):
        clone = st.text_input("Dossier du clone Bakery Demo (en dehors de perf-ia)", clone,
                              placeholder=r"C:\projets\bakerydemo")
        if clone and git(clone, "tag", "--list", "perf-v2"):
            save_prefs(bakery_clone=clone)
            st.rerun()
        st.info("Bakery Demo n'est pas encore préparée : page « 2. Applications testées », ou "
                "`python projets-test/bakerydemo/preparer_bakerydemo.py C:\\projets\\bakerydemo`.")
        st.stop()
    refs = {"v1": "perf-v1", "v2": "perf-v2", "v1_bis": "perf-v1"}
    libelles = {"v1": "commit perf-v1 (projet officiel)", "v2": "commit perf-v2 (4 commits de nouvelle version)",
                "v1_bis": "commit perf-v1, une 2e fois"}
else:
    # Application ajoutée par l'utilisateur (sans v1/ ni v2/ dans le dépôt) : deux commits Git ou deux dossiers
    source = st.radio("Où se trouvent les deux versions de l'application ?",
                      ["Deux commits d'un dépôt Git", "Deux dossiers"], horizontal=True, key=f"source_{app}")
    if source.startswith("Deux commits"):
        mode_commits = True
        cle = f"clone_{app}"
        clone = st.text_input("Dossier du dépôt Git de l'application (clone en dehors de perf-ia)",
                              prefs().get(cle, ""), key=f"in_clone_{app}",
                              placeholder="Exemple : C:\\projets\\" + app + "  (tapez le chemin, puis Entrée)")
        if not clone and cfg.get("depot_url"):
            st.info(f"Dépôt enregistré pour cette application : {cfg['depot_url']}")
            if st.button("Cloner ce dépôt maintenant"):
                ok_clone, chemin, msg = cloner_depot(app, cfg["depot_url"])
                if ok_clone:
                    save_prefs(**{cle: chemin})
                    st.rerun()
                st.error(f"Clonage impossible : {msg}")
        if not clone:
            st.info("Indiquez où se trouve le dépôt Git de l'application (`git clone <url> C:\\projets\\" + app
                    + "`), puis les deux commits à comparer.")
            st.stop()
        if not git(clone, "rev-parse", "--git-dir"):
            st.error(f"« {clone} » n'est pas un dépôt Git.")
            st.stop()
        if clone != prefs().get(cle):
            save_prefs(**{cle: clone})
        ca, cb = st.columns(2)
        ref1 = ca.text_input("Version de référence (v1) : commit, tag ou branche", "HEAD~1", key=f"ref1_{app}")
        ref2 = cb.text_input("Nouvelle version (v2) : commit, tag ou branche", "HEAD", key=f"ref2_{app}")
        for r in (ref1, ref2):
            if not git(clone, "rev-parse", "--verify", f"{r}^{{commit}}"):
                st.error(f"« {r} » n'existe pas dans ce dépôt.")
                st.stop()
        refs = {"v1": ref1, "v2": ref2, "v1_bis": ref1}
        libelles = {r: f"commit {git(clone, 'rev-parse', '--short', refs[r])} ({refs[r]})"
                       + (", une 2e fois" if r == "v1_bis" else "") for r in refs}
    else:
        ca, cb = st.columns(2)
        k1, k2 = f"dossier_v1_{app}", f"dossier_v2_{app}"
        dv1 = ca.text_input("Dossier de la version de référence (v1)", prefs().get(k1, ""), key=f"in_{k1}",
                            placeholder="Exemple : C:\\projets\\" + app + "_v1  (puis Entrée)")
        dv2 = cb.text_input("Dossier de la nouvelle version (v2)", prefs().get(k2, ""), key=f"in_{k2}",
                            placeholder="Exemple : C:\\projets\\" + app + "_v2  (puis Entrée)")
        if not (dv1 and dv2):
            st.info("Indiquez les deux dossiers (le code de chaque version de l'application).")
            st.stop()
        for dv in (dv1, dv2):
            if not Path(dv).is_dir():
                st.error(f"Dossier introuvable : {dv}")
                st.stop()
        if (dv1, dv2) != (prefs().get(k1), prefs().get(k2)):
            save_prefs(**{k1: dv1, k2: dv2})
        sources = {"v1": ["--dossier", dv1], "v2": ["--dossier", dv2], "v1_bis": ["--dossier", dv1]}
        libelles = {"v1": f"dossier {dv1}", "v2": f"dossier {dv2}", "v1_bis": f"dossier {dv1}, une 2e fois"}
if mode_commits:
    sources = {r: ["--projet", clone, "--commit", refs[r]] for r in refs}

c1, c2, c3 = st.columns([2, 1, 1])
nom = c1.text_input("Dossier de l'expérience (dans resultats/)", app)
duree = c2.number_input("Durée par version (s)", 10, 600, int(cfg.get("duree_s", 60)), step=10)
users = c3.number_input("Utilisateurs virtuels", 1, 100, int(cfg.get("utilisateurs", 10)))
exp = RESULTATS / nom
st.session_state["experience"] = nom


def commande(role):
    return [sys.executable, str(OUTIL / "mesurer.py"), "--config", str(cfg_path), *sources[role],
            "--jtl", str(exp / f"{role}.jtl"), "--duree", str(duree), "--utilisateurs", str(users)]


# --------------------------------------------------------------------------- #
# Une carte par version
# --------------------------------------------------------------------------- #
TITRES = {"v1": "v1 : référence", "v2": "v2 : nouvelle version", "v1_bis": "v1 bis : test A/A (facultatif)"}

# Mesures demandées au clic précédent : exécutées ici, leur journal reste affiché
for role in st.session_state.pop("a_lancer", []):
    code, lignes = executer(commande(role), f"JMeter mesure {role.replace('_', ' ')}…")
    if code != 0:
        st.error(f"La mesure de {role} a échoué. Fin du journal :")
        st.code("".join(lignes[-25:]), language="text")
        break

cols = st.columns(3)
for col, role in zip(cols, ["v1", "v2", "v1_bis"]):
    with col.container(border=True):
        st.markdown(f"**{TITRES[role]}**")
        st.caption(libelles[role])
        i = info_jtl(exp / f"{role}.jtl")
        if i:
            n = f"{i[0]:,}".replace(",", " ")
            st.markdown(f"✅ `{role}.jtl` : **{n}** requêtes, {i[1]} erreur(s)  \n"
                        f"<span style='color:#52514e'>mesuré le {i[2]}</span>", unsafe_allow_html=True)
        else:
            st.markdown("⬜ pas encore mesuré")
        if st.button(f"Mesurer {role.replace('_', ' ')} avec JMeter", key=f"btn_{role}",
                     type="primary" if (role != "v1_bis" and not i) else "secondary"):
            st.session_state["a_lancer"] = [role]
            st.rerun()
if st.button("Mesurer v1 puis v2 à la suite"):
    st.session_state["a_lancer"] = ["v1", "v2"]
    st.rerun()

if info_jtl(exp / "v1.jtl") and info_jtl(exp / "v2.jtl"):
    st.success("Les deux fichiers .jtl sont prêts : passez à l'analyse.")
    st.page_link("analyse.py", label="Phase 2 : analyser les .jtl (statistiques + IA)", icon="🤖")

# --------------------------------------------------------------------------- #
# Les mêmes mesures dans le terminal
# --------------------------------------------------------------------------- #
with st.expander("Faire la même chose dans le terminal"):
    st.markdown("**Avec notre script** (il démarre l'application, lance JMeter, puis l'arrête) :")
    st.code("\n".join(cmd_affichee(commande(r)) for r in ["v1", "v2"]), language="bash")
    st.markdown("**À la main, avec JMeter seul** (deux terminaux) :")
    port = 8101
    demarrage = cfg.get("demarrage", "").format(port=port, python="python")
    if mode_commits:
        dossier = clone + (f"/{cfg['dossier_app']}" if cfg.get("dossier_app") else "")
    else:
        dossier = libelles["v1"].replace("dossier ", "")
    env = "\n".join(f'$env:{k}="{v}"' for k, v in cfg.get("env", {}).items() if "{port}" not in str(v))
    prep = "\n".join(c.format(python="python") for c in (cfg.get("preparation") or []))
    t1 = (f"# Terminal 1 : démarrer la version v1\ncd {dossier}\n"
          + (f"git checkout {refs['v1']}\n" if mode_commits else "")
          + (env + "\n" if env else "") + (prep + "\n" if prep else "") + demarrage)
    plan = (PROJETS / app / cfg.get("plan_jmeter", "")).relative_to(REPO)
    t2 = (f"# Terminal 2 : JMeter joue le plan de test sur la version v1\n"
          f"jmeter -n -t {plan} -l resultats/{nom}/v1.jtl -Jhost=127.0.0.1 -Jport={port} "
          f"-Jusers={users} -Jramp={cfg.get('montee_s', 5)} -Jduration={duree} "
          f"-Jjmeter.save.saveservice.output_format=csv -e -o resultats/{nom}/rapport_jmeter_v1")
    st.code(t1, language="powershell")
    st.code(t2, language="bash")
    st.caption("Puis Ctrl+C dans le terminal 1, et la même chose pour v2"
               + (f" (git checkout {refs['v2']})." if mode_commits else " (dossier v2)."))
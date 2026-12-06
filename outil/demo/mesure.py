"""Page « 3. Mesurer avec JMeter » (phase 1) : un fichier .jtl par version."""
import sys

import streamlit as st

from commun import (OUTIL, PROJETS, REPO, RESULTATS, cmd_affichee, executer, git, info_jtl, jload, prefs,
                    save_prefs, style)

style()
st.title("Phase 1 : mesurer chaque version avec JMeter")
st.markdown("Pour chaque version : l'application est démarrée, **JMeter** joue le plan de test **.jmx** "
            "(des utilisateurs virtuels envoient de vraies requêtes), puis l'application est arrêtée. "
            "Résultat : **un fichier .jtl par version**. Le même .jmx est utilisé pour toutes les versions.")

APPS = {"bakerydemo": "🥖 Bakery Demo (vraie application GitHub)", "shopapi": "🛒 ShopAPI",
        "bibliotheque": "📚 Bibliothèque"}
app = st.radio("Application", list(APPS), format_func=APPS.get, horizontal=True)
cfg_path = PROJETS / app / "perf-ia.json"
cfg = jload(cfg_path) or {}

# Les versions à mesurer
if app == "bakerydemo":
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
    sources = {"v1": ["--projet", clone, "--commit", "perf-v1"], "v2": ["--projet", clone, "--commit", "perf-v2"],
               "v1_bis": ["--projet", clone, "--commit", "perf-v1"]}
    libelles = {"v1": "commit perf-v1 (projet officiel)", "v2": "commit perf-v2 (4 commits de nouvelle version)",
                "v1_bis": "commit perf-v1, une 2e fois"}
else:
    d = PROJETS / app
    sources = {"v1": ["--dossier", str(d / "v1")], "v2": ["--dossier", str(d / "v2")],
               "v1_bis": ["--dossier", str(d / "v1")]}
    libelles = {"v1": f"dossier projets-test/{app}/v1", "v2": f"dossier projets-test/{app}/v2",
                "v1_bis": f"dossier projets-test/{app}/v1, une 2e fois"}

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
    dossier = libelles["v1"].replace("dossier ", "") if app != "bakerydemo" else prefs().get("bakery_clone", "")
    env = "\n".join(f'$env:{k}="{v}"' for k, v in cfg.get("env", {}).items() if "{port}" not in str(v))
    prep = "\n".join(c.format(python="python") for c in (cfg.get("preparation") or []))
    t1 = (f"# Terminal 1 : démarrer la version v1\ncd {dossier}\n"
          + ("git checkout perf-v1\n" if app == "bakerydemo" else "")
          + (env + "\n" if env else "") + (prep + "\n" if prep else "") + demarrage)
    plan = (PROJETS / app / cfg.get("plan_jmeter", "")).relative_to(REPO)
    t2 = (f"# Terminal 2 : JMeter joue le plan de test sur la version v1\n"
          f"jmeter -n -t {plan} -l resultats/{nom}/v1.jtl -Jhost=127.0.0.1 -Jport={port} "
          f"-Jusers={users} -Jramp={cfg.get('montee_s', 5)} -Jduration={duree} "
          f"-Jjmeter.save.saveservice.output_format=csv -e -o resultats/{nom}/rapport_jmeter_v1")
    st.code(t1, language="powershell")
    st.code(t2, language="bash")
    st.caption("Puis Ctrl+C dans le terminal 1, et la même chose pour v2"
               + (" (git checkout perf-v2)." if app == "bakerydemo" else " (dossier v2)."))

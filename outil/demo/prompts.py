"""Page « Le prompt de l'IA » : les deux prompts utilisés et le journal de prompts."""
import streamlit as st

from commun import PROMPTS, style

style()
st.title("Le prompt de l'IA")
st.markdown(
    "L'IA a **deux rôles**, chacun avec son prompt : l'**analyste** lit les statistiques et répond en JSON "
    "(régressions, goulots, causes probables, verdict) ; le JSON est vérifié par le code ; puis le "
    "**rédacteur** transforme ce JSON en rapport. Le prompt a été amélioré pas à pas à partir des erreurs "
    "mesurées de l'IA : le **journal de prompts** raconte ces étapes.")

c = st.columns(3)
for col, (titre, texte) in zip(c, [
        ("Ce que l'IA reçoit", "le résumé statistique calculé par Python (jamais le .jtl brut, jamais la "
                               "vérité terrain) et, si elle existe, la description de l'application"),
        ("Ce qu'on lui interdit", "recalculer ou inventer des chiffres ; présenter une cause comme "
                                  "certaine ; oublier un endpoint"),
        ("Ce que le code vérifie", "JSON valide, endpoints existants, chiffres exacts, aucun oubli "
                                   "(garde-fou), puis évaluation avec la vérité terrain")]):
    col.markdown(f'<div class="carte"><b>{titre}</b><br><span style="color:#52514e">{texte}</span></div>',
                 unsafe_allow_html=True)

onglets = st.tabs(["🔎 Prompt de l'analyste", "📝 Prompt du rédacteur", "📓 Journal de prompts"])
for onglet, fichier in zip(onglets[:2], ["analyste.md", "redacteur.md"]):
    with onglet:
        texte = (PROMPTS / fichier).read_text(encoding="utf-8")
        st.caption(f"Fichier `outil/prompts/{fichier}` · {len(texte.split())} mots")
        st.code(texte, language="markdown", wrap_lines=True)
with onglets[2]:
    journal = PROMPTS / "journal_prompts.md"
    st.markdown(journal.read_text(encoding="utf-8") if journal.exists() else "_Journal introuvable._")

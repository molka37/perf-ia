"""
Connexion à l'interface (démo et tableau de bord).

Identifiant et mot de passe : admin / admin par défaut ; APP_USER et APP_PASSWORD
(fichier .env ou variables d'environnement) les remplacent.
"""
import hmac
import os

import streamlit as st

from env_local import charger_env


def _valide(utilisateur: str, mot_de_passe: str) -> bool:
    charger_env()
    attendu_u = os.environ.get("APP_USER", "admin")
    attendu_m = os.environ.get("APP_PASSWORD", "admin")
    ok_u = hmac.compare_digest(utilisateur.encode(), attendu_u.encode())
    ok_m = hmac.compare_digest(mot_de_passe.encode(), attendu_m.encode())
    return ok_u and ok_m


def exiger_connexion() -> None:
    """Affiche le formulaire et arrête la page tant que l'utilisateur n'est pas connecté."""
    if st.session_state.get("connecte"):
        if st.sidebar.button("Se déconnecter", icon="🔒"):
            st.session_state.clear()
            st.rerun()
        return

    _, centre, _ = st.columns([1, 1, 1])
    with centre:
        st.title("🔐 perf-ia")
        with st.form("connexion"):
            utilisateur = st.text_input("Utilisateur")
            mot_de_passe = st.text_input("Mot de passe", type="password")
            envoye = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if envoye:
            if _valide(utilisateur, mot_de_passe):
                st.session_state["connecte"] = True
                st.rerun()
            st.error("Utilisateur ou mot de passe incorrect.")
    st.stop()

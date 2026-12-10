"""
Interface de démonstration de perf-ia (sujet 11) : tout le travail dans une seule application.

    streamlit run outil/demo/app.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from auth import exiger_connexion

st.set_page_config(page_title="perf-ia : performance et régressions par IA", page_icon="📈", layout="wide")
exiger_connexion()

st.navigation([
    st.Page("accueil.py", title="1. Le projet", icon="🏠", default=True),
    st.Page("applications.py", title="2. Applications testées", icon="🧩"),
    st.Page("mesure.py", title="3. Mesurer avec JMeter", icon="⏱️"),
    st.Page("analyse.py", title="4. Analyser les .jtl (IA)", icon="🤖"),
    st.Page("resultats.py", title="5. Résultats et validation", icon="📊"),
    st.Page("bilan.py", title="6. Bilan de l'IA", icon="🧪"),
    st.Page("prompts.py", title="7. Le prompt de l'IA", icon="✍️"),
    st.Page("ci.py", title="8. Intégration continue", icon="⚙️"),
]).run()

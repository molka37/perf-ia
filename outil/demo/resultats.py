"""Page « Résultats et validation » : le tableau de bord de perf-ia (outil/dashboard/app.py)."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parent.parent / "dashboard" / "app.py"), run_name="__main__",
               init_globals={"CONNEXION_FAITE": True})   # déjà demandée par demo/app.py

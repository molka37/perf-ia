"""
DÉMONSTRATION en une commande : ShopAPI v1 contre v2 (5 régressions injectées), avec test A/A
et évaluation de l'IA. Équivaut à :

  python outil/perf_ia.py dossiers --base projets-test/shopapi/v1 --head projets-test/shopapi/v2 \
         --config projets-test/shopapi/perf-ia.json --out resultats/dernier --aa

  python outil/run_pipeline.py                     (60 s par version, 10 utilisateurs)
  python outil/run_pipeline.py --app bibliotheque  (2e application d'exemple)
  python outil/run_pipeline.py --no-ai             (sans LLM)

Ensuite : streamlit run outil/dashboard/app.py
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent          # dossier outil/
sys.path.insert(0, str(ROOT))
from env_local import charger_env  # noqa: E402
charger_env()
REPO = ROOT.parent

p = argparse.ArgumentParser()
p.add_argument("--app", default="shopapi", help="dossier dans projets-test/ (shopapi, bibliotheque)")
p.add_argument("--users", type=int)
p.add_argument("--duration", type=float)
p.add_argument("--out", default=str(REPO / "resultats" / "dernier"))
p.add_argument("--no-ai", action="store_true")
p.add_argument("--no-aa", action="store_true", help="sans le test A/A")
p.add_argument("--gate", action="store_true", help="code de sortie 1 si régression (CI)")
a = p.parse_args()

app = REPO / "projets-test" / a.app
cmd = [sys.executable, str(ROOT / "perf_ia.py"), "dossiers", "--base", str(app / "v1"),
       "--head", str(app / "v2"), "--config", str(app / "perf-ia.json"),
       "--out", str(Path(a.out).resolve())]
if not a.no_aa:
    cmd.append("--aa")
if a.no_ai:
    cmd.append("--no-ai")
if a.gate:
    cmd.append("--gate")
if a.users:
    cmd += ["--users", str(a.users)]
if a.duration:
    cmd += ["--duration", str(a.duration)]
print("$", " ".join(cmd))
sys.exit(subprocess.run(cmd, cwd=ROOT).returncode)

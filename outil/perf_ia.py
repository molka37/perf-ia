"""
perf_ia : analyse de performance et détection de régressions par IA (sujet 11).

Deux phases :
  PHASE 1, mesurer chaque version avec JMeter (un fichier .jtl par version) :
     python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v1 --jtl resultats/shopapi/v1.jtl
     python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v2 --jtl resultats/shopapi/v2.jtl

  PHASE 2, analyser les deux .jtl (statistiques + IA + évaluation) :
     python outil/perf_ia.py compare --baseline resultats/shopapi/v1.jtl --candidate resultats/shopapi/v2.jtl \
            --ground-truth projets-test/shopapi/ground_truth.json --out resultats/shopapi

  Les deux phases enchaînées en une commande (utilisé par la CI) :
     python outil/perf_ia.py commits --project . --base HEAD~1 --config projets-test/shopapi/perf-ia.json --gate
     python outil/perf_ia.py dossiers --base projets-test/shopapi/v1 --head projets-test/shopapi/v2 --config ...

  Voir les résultats :  streamlit run outil/demo/app.py
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

PY = sys.executable
ROOT = Path(__file__).resolve().parent          # dossier outil/
sys.path.insert(0, str(ROOT))
from env_local import charger_env  # noqa: E402  (fichier .env : clé de l'IA, JMeter)
charger_env()
REPO = ROOT.parent                              # racine du dépôt
DEFAULT_OUT = REPO / "resultats" / "dernier"


def sh(*args):
    print("\n$", " ".join(str(a) for a in args))
    subprocess.run([PY, *map(str, args)], cwd=ROOT, check=True)


def analyse(base_jtl, cand_jtl, out: Path, a, prefix=""):
    """Analyse pandas + IA + évaluation pour un couple de JTL ; écrit dans out/ avec un préfixe."""
    f = lambda name: out / f"{prefix}{name}"
    sh("analysis/analyze.py", "--baseline", base_jtl, "--candidate", cand_jtl,
       "--out", f("summary.json"), "--rules-out", f("baseline.json"), "--warmup", a.warmup)
    for name in ("ai_analysis.json", "rapport_ia.md", "ai_trace.json", "evaluation.json"):
        f(name).unlink(missing_ok=True)
    if not a.no_ai:
        cmd = ["ai/agent.py", "--summary", f("summary.json"), "--out", f("ai_analysis.json"),
               "--report", f("rapport_ia.md"), "--trace", f("ai_trace.json")]
        if a.context:
            cmd += ["--context", a.context]
        sh(*cmd)
    gt = a.ground_truth if not prefix else (ROOT / "evaluation/ground_truth_aa.json")
    if gt:
        sh("evaluation/evaluate.py", "--ground-truth", gt, "--summary", f("summary.json"),
           "--ai", f("ai_analysis.json"), "--report", f("rapport_ia.md"),
           "--baseline", f("baseline.json"), "--trace", f("ai_trace.json"),
           "--out", f("evaluation.json"))


def verdict(out: Path):
    ai, rules = out / "ai_analysis.json", out / "baseline.json"
    src = ai if ai.exists() else rules
    data = json.loads(src.read_text(encoding="utf-8"))
    print(f"\n=== Verdict ({'IA' if src == ai else 'détecteur sans IA'}) : {data['verdict']} ===")
    for r in data["regressions"]:
        print(f"  - [{r['severite']}] {r['endpoint']} ({r['type']})")
    return data["verdict"]


def cmd_compare(a, out: Path, aa_jtl=None):
    out.mkdir(parents=True, exist_ok=True)
    # Copie des JTL sous des noms fixes, lus par le tableau de bord
    for src, name in ((a.baseline, "v1.jtl"), (a.candidate, "v2.jtl"), (aa_jtl, "v1_bis.jtl")):
        if src and Path(src).resolve() != (out / name).resolve():
            shutil.copyfile(src, out / name)
    analyse(out / "v1.jtl", out / "v2.jtl", out, a)
    if aa_jtl:
        analyse(out / "v1.jtl", out / "v1_bis.jtl", out, a, prefix="aa_")
    v = verdict(out)
    print(f"\nTableau de bord :  streamlit run outil/dashboard/app.py -- --results {out}")
    if a.gate and v != "OK":
        sys.exit(1)


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("dossiers", "commits"):
        # Comparaison de deux versions d'une application : deux dossiers ou deux commits Git
        sys.exit(subprocess.run([PY, str(ROOT / "tools/compare_versions.py"), *sys.argv[1:]]).returncode)
    p = argparse.ArgumentParser(description="Analyse de performance et détection de régressions par IA",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--out", default=str(DEFAULT_OUT))
        sp.add_argument("--context", help="fichier texte décrivant l'application (pour l'IA)")
        sp.add_argument("--ground-truth", help="régressions connues (JSON) pour évaluer l'IA")
        sp.add_argument("--no-ai", action="store_true")
        sp.add_argument("--warmup", type=float, default=5)
        sp.add_argument("--gate", action="store_true")

    sub.add_parser("dossiers", help="comparer deux dossiers (démarrage + JMeter + analyse)")
    sub.add_parser("commits", help="comparer deux commits Git (démarrage + JMeter + analyse)")
    c = sub.add_parser("compare", help="analyser deux fichiers JTL existants")
    c.add_argument("--baseline", required=True, help="JTL de la version de référence")
    c.add_argument("--candidate", required=True, help="JTL de la nouvelle version")
    c.add_argument("--aa", help="(facultatif) 2e JTL de la version de référence, pour un test A/A")
    common(c)

    a = p.parse_args()
    # Les étapes tournent depuis outil/ : tous les chemins donnés sont rendus absolus
    for attr in ("baseline", "candidate", "aa", "context", "ground_truth", "out"):
        v = getattr(a, attr, None)
        if isinstance(v, str) and v:
            setattr(a, attr, str(Path(v).resolve()))
    cmd_compare(a, Path(a.out), a.aa)

if __name__ == "__main__":
    main()

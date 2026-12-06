"""
PHASE 1 : MESURER une version d'une application avec Apache JMeter  ->  un fichier .jtl

    python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v1 --jtl resultats/shopapi/v1.jtl
    python outil/mesurer.py --config projets-test/shopapi/perf-ia.json --dossier projets-test/shopapi/v2 --jtl resultats/shopapi/v2.jtl

Une version peut aussi être un COMMIT d'un dépôt Git :
    python outil/mesurer.py --config projets-test/bakerydemo/perf-ia.json --projet C:\\projets\\bakerydemo --commit perf-v1 --jtl resultats/bakerydemo/v1.jtl

Étapes : (extraction du commit) -> préparation éventuelle (base de données...) -> démarrage de
l'application -> préchauffage -> JMeter avec le plan .jmx de l'application -> arrêt.
Puis PHASE 2, l'analyse des deux .jtl :  python outil/perf_ia.py compare --baseline v1.jtl --candidate v2.jtl
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

OUTIL = Path(__file__).resolve().parent
sys.path.insert(0, str(OUTIL / "tools"))
sys.path.insert(0, str(OUTIL))
import compare_versions as cv  # noqa: E402  (démarrage, préparation, arrêt d'une application)
import jmeter  # noqa: E402

ROLES = {"v1": "référence (v1)", "v2": "nouvelle (v2)", "v1_bis": "référence-bis (A/A)"}


def main():
    p = argparse.ArgumentParser(description="Mesurer UNE version avec JMeter (-> fichier .jtl)")
    p.add_argument("--config", required=True, help="perf-ia.json de l'application (plan JMeter, démarrage)")
    p.add_argument("--dossier", help="dossier de la version (ex. projets-test/shopapi/v1)")
    p.add_argument("--projet", help="dépôt Git de l'application (avec --commit)")
    p.add_argument("--commit", help="commit, tag ou branche à mesurer (avec --projet)")
    p.add_argument("--jtl", required=True, help="fichier .jtl à écrire (ex. resultats/shopapi/v1.jtl)")
    p.add_argument("--duree", type=float, help="durée du test en secondes (sinon celle de la config)")
    p.add_argument("--utilisateurs", type=int, help="utilisateurs virtuels (sinon ceux de la config)")
    p.add_argument("--port", type=int, default=8101)
    p.add_argument("--sans-html", action="store_true", help="sans le rapport HTML de JMeter")
    a = p.parse_args()
    if not a.dossier and not (a.projet and a.commit):
        p.error("indiquez --dossier, ou --projet et --commit")

    cfg_path = Path(a.config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    projet = Path(a.projet).resolve() if a.projet else None
    ns = SimpleNamespace(search_dirs=[cfg_path.parent] + ([projet] if projet else []), skip_install=False,
                         users=a.utilisateurs, duration=a.duree, no_html=a.sans_html)
    ns.plan = cv.resolve_file(cfg["plan_jmeter"], ns)
    jmeter.trouver_jmeter()
    jtl = Path(a.jtl).resolve()
    out = jtl.parent
    out.mkdir(parents=True, exist_ok=True)
    role = jtl.stem

    tmp = None
    try:
        if a.commit:
            tmp = Path(tempfile.mkdtemp(prefix="perf-ia-"))
            print(f"Extraction du commit {a.commit} de {projet} (dossier temporaire)")
            cv.git(projet, "worktree", "add", "--detach", str(tmp / "v"), a.commit)
            app_dir = tmp / "v" / cfg.get("dossier_app", ".")
            info = cv.describe_commit(projet, a.commit)
        else:
            app_dir = Path(a.dossier).resolve()
            info = {"type": "dossier", "sha": app_dir.name, "message": str(app_dir)}
        print(f"Plan JMeter : {ns.plan}")
        cv.run_version(ROLES.get(role, role), app_dir, cfg, a.port, jtl, ns, out, f"rapport_jmeter_{role}")
    finally:
        if tmp:
            cv.git(projet, "worktree", "remove", "--force", str(tmp / "v"), check=False)
            shutil.rmtree(tmp, ignore_errors=True)

    # Ce qui a été mesuré (affiché par le tableau de bord, utilisé par l'analyse)
    if role in ("v1", "v2"):
        vfile = out / "versions.json"
        versions = json.loads(vfile.read_text(encoding="utf-8")) if vfile.exists() else {}
        versions[role] = info
        versions["application"] = cfg_path.parent.name
        vfile.write_text(json.dumps(versions, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nMesure terminée : {jtl}")
    if not a.sans_html:
        print(f"Rapport HTML de JMeter : {out / f'rapport_jmeter_{role}' / 'index.html'}")


if __name__ == "__main__":
    main()

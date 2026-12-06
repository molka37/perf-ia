"""
Compare la performance de DEUX VERSIONS d'une application, données :
  - soit par deux DOSSIERS   : python outil/perf_ia.py dossiers --base chemin/v1 --head chemin/v2 --config ...
  - soit par deux COMMITS Git : python outil/perf_ia.py commits  --project chemin/depot --base HEAD~1 --config ...

Pour chaque version : démarrage (commande de la configuration), test de charge avec
APACHE JMETER (plan .jmx de l'application) -> fichier .jtl + rapport HTML, arrêt.
Les deux versions ne tournent jamais en même temps. Puis analyse (statistiques + IA + garde-fou)
avec perf_ia.py compare.

Fichier de configuration (perf-ia.json), placé où l'on veut (ex. projets-test/<app>/perf-ia.json) ;
les fichiers qu'il cite sont cherchés à côté de lui, puis dans le projet testé :
{
  "demarrage": "{python} -m uvicorn main:app --port {port}",  # {port} et {python} sont remplacés
  "demarrage_windows": "...",              # facultatif : commande différente sous Windows
  "installation": "pip install -r requirements.txt",   # facultatif, lancé dans chaque version
  "preparation": ["{python} manage.py migrate", ...],  # facultatif : avant le démarrage (base de données...)
  "preparation_si_absent": "db.sqlite3",   # facultatif : ne préparer que si ce fichier n'existe pas encore
  "prechauffage": ["/", "/blog/"],         # facultatif : URL appelées une fois avant la mesure (caches, images)
  "entetes": {"X-Forwarded-Proto": "https"},  # facultatif : en-têtes HTTP de la vérification et du préchauffage
  "env": {"SERVER_PORT": "{port}"},        # facultatif : variables d'environnement
  "plan_jmeter": "shopapi.jmx",            # plan de test JMeter (le même pour les 2 versions)
  "verification": "/health",               # URL qui répond quand l'application est prête
  "attente_demarrage_s": 90,
  "utilisateurs": 10, "montee_s": 5, "duree_s": 60,
  "contexte": "contexte.md",               # facultatif : description de l'application pour l'IA
  "verite_terrain": "ground_truth.json",   # facultatif : régressions connues -> évaluation de l'IA
  "dossier_app": "chemin/dans/le/depot"    # mode commits : sous-dossier de l'application
}
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "jmeter"))
import jmeter  # noqa: E402  (lancement d'Apache JMeter)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env_local import charger_env  # noqa: E402  (fichier .env : clé de l'IA, JMeter)
charger_env()

TOOL = Path(__file__).resolve().parent.parent      # dossier de l'outil perf-ia
PY = sys.executable
WINDOWS = os.name == "nt"


# --------------------------------------------------------------------------- #
# Git
# --------------------------------------------------------------------------- #
def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} a échoué : {r.stderr.strip()}")
    return r.stdout.strip()


def describe_commit(repo, ref):
    return {"type": "commit", "ref": ref, "sha": git(repo, "rev-parse", "--short", ref),
            "message": git(repo, "log", "-1", "--format=%s", ref)}


# --------------------------------------------------------------------------- #
# Démarrage / arrêt d'une version
# --------------------------------------------------------------------------- #
def start(cmd, cwd, env, port, check_path, timeout, log_path, headers=None):
    full_env = {**os.environ, **{k: str(v).format(port=port) for k, v in env.items()}}
    kwargs = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS
              else {"start_new_session": True})
    log = open(log_path, "a", encoding="utf-8")
    proc = subprocess.Popen(cmd.format(port=port, python=f'"{PY}"'), shell=True, cwd=cwd,
                            env=full_env, stdout=log, stderr=subprocess.STDOUT, **kwargs)
    url = f"http://127.0.0.1:{port}{check_path or '/'}"
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            break
        try:
            requests.get(url, timeout=2, allow_redirects=False, headers=headers or {})
            print(f"   prête en {time.time() - t0:.0f} s sur le port {port}")
            return proc
        except requests.RequestException:
            time.sleep(1)
    stop(proc)
    tail = Path(log_path).read_text(encoding="utf-8", errors="replace")[-1500:]
    raise SystemExit(f"L'application ne répond pas sur {url}. Fin de son journal :\n{tail}")


def stop(proc):
    """Arrête l'application ET ses processus enfants (indispensable avec shell=True)."""
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        if not WINDOWS:
            os.killpg(proc.pid, signal.SIGKILL)


def resolve_file(rel, a, required=True):
    """Fichier cité par la config : cherché à côté de la config, puis dans le projet."""
    rel_path = Path(rel)
    if rel_path.exists():                      # chemin absolu, ou relatif au dossier courant
        return rel_path.resolve()
    for d in a.search_dirs:
        if (d / rel).exists():
            return d / rel
    if required:
        raise SystemExit(f"Fichier introuvable : {rel} (cherché dans {', '.join(map(str, a.search_dirs))})")
    return None


def prepare(app_dir, cfg, log_path):
    """Préparation d'une version avant son démarrage (ex. créer la base et charger les données)."""
    cmds = cfg.get("preparation") or []
    if isinstance(cmds, str):
        cmds = [cmds]
    marker = cfg.get("preparation_si_absent")
    if not cmds or (marker and (Path(app_dir) / marker).exists()):
        return
    t0 = time.time()
    env = {**os.environ, **{k: str(v) for k, v in cfg.get("env", {}).items() if "{port}" not in str(v)}}
    with open(log_path, "a", encoding="utf-8") as log:
        for c in cmds:
            c = c.format(python=f'"{PY}"')
            log.write(f"$ {c}\n"); log.flush()
            r = subprocess.run(c, shell=True, cwd=app_dir, env=env, stdout=log, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                tail = Path(log_path).read_text(encoding="utf-8", errors="replace")[-1500:]
                raise SystemExit(f"Préparation échouée ({c}). Fin du journal :\n{tail}")
    print(f"   préparation terminée en {time.time() - t0:.0f} s : "
          + " ; ".join(c.format(python="python") for c in cmds))


def warm_up(port, paths, headers=None):
    """Appelle une fois chaque URL : les traitements « première fois » (images, caches) ne doivent
    pas être mesurés comme des lenteurs. Les deux versions sont préchauffées de la même façon."""
    if not paths:
        return
    t0, ok = time.time(), 0
    for path in paths:
        try:
            ok += requests.get(f"http://127.0.0.1:{port}{path}", timeout=120, headers=headers or {},
                               allow_redirects=False).status_code < 400
        except requests.RequestException:
            pass
    print(f"   préchauffage : {ok}/{len(paths)} URL en {time.time() - t0:.0f} s")


def run_version(name, app_dir, cfg, port, out_jtl, a, out, html_name):
    print(f"\n=== Version {name} : {app_dir} ===")
    if not Path(app_dir).is_dir():
        raise SystemExit(f"Dossier introuvable : {app_dir}")
    if cfg.get("installation") and not a.skip_install:
        print(f"   installation : {cfg['installation']}")
        subprocess.run(cfg["installation"].format(python=f'"{PY}"'), shell=True, cwd=app_dir, check=True)
    prepare(app_dir, cfg, out / f"journal_application_{name.split()[0]}_{port}.log")
    cmd = cfg.get("demarrage_windows", cfg["demarrage"]) if WINDOWS else cfg["demarrage"]
    print(f"   démarrage de l'application : {cmd.format(port=port, python='python')}")
    proc = start(cmd, app_dir, cfg.get("env", {}), port, cfg.get("verification"),
                 cfg.get("attente_demarrage_s", 90), out / f"journal_application_{name.split()[0]}_{port}.log",
                 cfg.get("entetes"))
    try:
        warm_up(port, cfg.get("prechauffage"), cfg.get("entetes"))
        jmeter.executer(a.plan, "127.0.0.1", port, out_jtl,
                        users=a.users or cfg.get("utilisateurs", 10),
                        ramp=cfg.get("montee_s", 5),
                        duration=a.duration or cfg.get("duree_s", 60),
                        html_dir=None if a.no_html else out / html_name)
    finally:
        stop(proc)
        print("   application arrêtée")


# --------------------------------------------------------------------------- #
# Programme principal
# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser(description="Comparer la performance de deux versions")
    sub = p.add_subparsers(dest="mode", required=True)

    def common(sp):
        sp.add_argument("--config", required=True, help="fichier perf-ia.json")
        sp.add_argument("--out", default=str(TOOL.parent / "resultats" / "dernier"))
        sp.add_argument("--aa", action="store_true", help="2e passage de la référence (test A/A)")
        sp.add_argument("--users", type=int, help="remplace 'utilisateurs' de la config")
        sp.add_argument("--duration", type=float, help="remplace 'duree_s' de la config")
        sp.add_argument("--ground-truth", help="régressions connues (remplace 'verite_terrain')")
        sp.add_argument("--no-ground-truth", action="store_true", help="ne pas évaluer l'IA")
        sp.add_argument("--skip-install", action="store_true")
        sp.add_argument("--no-ai", action="store_true")
        sp.add_argument("--gate", action="store_true", help="code de sortie 1 si régression")
        sp.add_argument("--port", type=int, default=8101)
        sp.add_argument("--no-html", action="store_true", help="sans le rapport HTML de JMeter")

    d = sub.add_parser("dossiers", help="deux dossiers (ex. projets-test/shopapi/v1 et v2)")
    d.add_argument("--base", required=True, help="dossier de la version de référence")
    d.add_argument("--head", required=True, help="dossier de la nouvelle version")
    common(d)

    c = sub.add_parser("commits", help="deux commits d'un dépôt Git")
    c.add_argument("--project", default=".", help="dossier du dépôt Git")
    c.add_argument("--base", default="HEAD~1", help="version de référence (commit, branche, tag)")
    c.add_argument("--head", default=None, help="nouvelle version ; par défaut : le dossier de travail")
    common(c)
    a = p.parse_args()

    cfg_path = Path(a.config).resolve()
    if not cfg_path.exists():
        raise SystemExit(f"Configuration introuvable : {cfg_path}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    project = Path(a.project).resolve() if a.mode == "commits" else None
    a.search_dirs = [cfg_path.parent] + ([project] if project else [])
    a.plan = resolve_file(cfg["plan_jmeter"], a)
    jmeter.trouver_jmeter()                       # erreur claire tout de suite si JMeter manque
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    tmp = Path(tempfile.mkdtemp(prefix="perf-ia-"))
    worktrees = []
    try:
        if a.mode == "dossiers":
            base_dir, head_dir = Path(a.base).resolve(), Path(a.head).resolve()
            info = {"v1": {"type": "dossier", "sha": base_dir.name, "message": str(base_dir)},
                    "v2": {"type": "dossier", "sha": head_dir.name, "message": str(head_dir)}}
        else:
            sub_app = cfg.get("dossier_app", ".")
            base_root = tmp / "base"
            git(project, "worktree", "add", "--detach", str(base_root), a.base)
            worktrees.append(base_root)
            head_root = project
            if a.head:
                head_root = tmp / "head"
                git(project, "worktree", "add", "--detach", str(head_root), a.head)
                worktrees.append(head_root)
            base_dir, head_dir = base_root / sub_app, head_root / sub_app
            info = {"v1": describe_commit(project, a.base),
                    "v2": describe_commit(project, a.head) if a.head else {
                        "type": "dossier de travail",
                        "sha": git(project, "rev-parse", "--short", "HEAD") + "+",
                        "message": "version actuelle (modifications non commitées comprises)"}}
        print(f"Référence (v1) : {info['v1']['sha']}  {info['v1']['message']}")
        print(f"Nouvelle  (v2) : {info['v2']['sha']}  {info['v2']['message']}")
        (out / "versions.json").write_text(json.dumps(info, ensure_ascii=False, indent=2),
                                           encoding="utf-8")

        run_version("référence (v1)", base_dir, cfg, a.port, out / "v1.jtl", a, out, "rapport_jmeter_v1")
        run_version("nouvelle (v2)", head_dir, cfg, a.port + 1, out / "v2.jtl", a, out, "rapport_jmeter_v2")
        if a.aa:
            run_version("référence-bis (A/A)", base_dir, cfg, a.port, out / "v1_bis.jtl", a, out,
                        "rapport_jmeter_v1_bis")
    finally:
        for w in worktrees:
            git(project, "worktree", "remove", "--force", str(w), check=False)
        shutil.rmtree(tmp, ignore_errors=True)

    cmd = [PY, str(TOOL / "perf_ia.py"), "compare", "--baseline", str(out / "v1.jtl"),
           "--candidate", str(out / "v2.jtl"), "--out", str(out)]
    if a.aa:
        cmd += ["--aa", str(out / "v1_bis.jtl")]
    for flag in ("no_ai", "gate"):
        if getattr(a, flag):
            cmd.append("--" + flag.replace("_", "-"))
    if cfg.get("contexte"):
        cmd += ["--context", str(resolve_file(cfg["contexte"], a))]
    # Vérité terrain : seulement pour comparer deux dossiers connus (régressions injectées),
    # ou si elle est donnée explicitement. Pour des commits réels, on ne la connaît pas.
    gt = a.ground_truth or (cfg.get("verite_terrain") if a.mode == "dossiers" else None)
    if gt and not a.no_ground_truth:
        cmd += ["--ground-truth", str(resolve_file(gt, a))]
    sys.exit(subprocess.run(cmd, cwd=TOOL).returncode)


if __name__ == "__main__":
    main()

"""
Lancement d'Apache JMeter, l'outil de test de charge utilisé par perf-ia.

  - trouver_jmeter() : localise JMeter (variable JMETER, puis PATH, puis C:\\apache-jmeter-*\\bin)
  - executer(...)    : lance un plan de test .jmx en mode console -> fichier .jtl + rapport HTML

Les plans .jmx de chaque application (projets-test/<app>/<app>.jmx) sont paramétrés par des
propriétés JMeter, passées avec -J :  -Jhost=127.0.0.1 -Jport=8001 -Jusers=10 -Jramp=5 -Jduration=60
"""
import glob
import os
import shutil
import subprocess
from pathlib import Path

WINDOWS = os.name == "nt"


# --------------------------------------------------------------------------- #
# Exécution
# --------------------------------------------------------------------------- #
def trouver_jmeter() -> str:
    """Ordre de recherche : variable d'environnement JMETER, puis le PATH, puis les dossiers
    habituels (C:\\apache-jmeter-*\\bin, /opt/apache-jmeter-*/bin)."""
    env = os.getenv("JMETER")
    if env and Path(env).exists():
        return env
    for name in (["jmeter.bat", "jmeter.cmd", "jmeter"] if WINDOWS else ["jmeter"]):
        found = shutil.which(name)
        if found:
            return found
    patterns = ([r"C:\apache-jmeter-*\bin\jmeter.bat", os.path.expanduser(r"~\apache-jmeter-*\bin\jmeter.bat")]
                if WINDOWS else ["/opt/apache-jmeter-*/bin/jmeter", os.path.expanduser("~/apache-jmeter-*/bin/jmeter")])
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    raise SystemExit(
        "JMeter introuvable. Installez-le (https://jmeter.apache.org, Java 8+ requis) puis, soit\n"
        "  - ajoutez son dossier bin au PATH,\n"
        "  - soit indiquez son chemin :  $env:JMETER=\"C:\\apache-jmeter-5.6.3\\bin\\jmeter.bat\"")


def executer(plan, host, port, out_jtl, users=10, ramp=5, duration=60, html_dir=None,
             extra_props=None):
    """Lance JMeter en mode console (-n). Écrit un .jtl (CSV) et, si demandé, le rapport HTML."""
    jmeter = trouver_jmeter()
    out_jtl = Path(out_jtl)
    out_jtl.parent.mkdir(parents=True, exist_ok=True)
    out_jtl.unlink(missing_ok=True)                 # JMeter ajoute à la fin d'un .jtl existant
    cmd = [jmeter, "-n", "-t", str(plan), "-l", str(out_jtl),
           f"-Jhost={host}", f"-Jport={port}", f"-Jusers={users}", f"-Jramp={ramp}",
           f"-Jduration={int(duration)}",
           # format CSV avec en-tête, celui qu'analyse perf-ia
           "-Jjmeter.save.saveservice.output_format=csv",
           "-Jjmeter.save.saveservice.print_field_names=true"]
    for k, v in (extra_props or {}).items():
        cmd.append(f"-J{k}={v}")
    if html_dir:
        html_dir = Path(html_dir)
        if html_dir.exists():
            shutil.rmtree(html_dir)                 # JMeter exige un dossier vide
        cmd += ["-e", "-o", str(html_dir)]
    print(f"   JMeter : {Path(plan).name}  ->  {out_jtl.name}"
          + (f"  (+ rapport HTML : {html_dir.name})" if html_dir else ""))
    print("   commande : jmeter " + " ".join(c for c in cmd[1:] if "saveservice" not in c))
    r = subprocess.run(cmd, shell=WINDOWS and jmeter.lower().endswith((".bat", ".cmd")))
    if r.returncode != 0 or not out_jtl.exists():
        raise SystemExit(f"JMeter a échoué (code {r.returncode}) : {' '.join(cmd)}")
    lignes = sum(1 for _ in open(out_jtl, encoding="utf-8", errors="replace")) - 1
    print(f"   {lignes} requêtes enregistrées dans {out_jtl}")
    return out_jtl

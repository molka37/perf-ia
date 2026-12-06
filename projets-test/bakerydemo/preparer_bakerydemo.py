"""
Prépare la démonstration sur une VRAIE application open source :
Wagtail Bakery Demo (https://github.com/wagtail/bakerydemo), le site de démonstration officiel
du CMS Wagtail (Python, Django, base SQLite, ~34 pages, recherche, API REST).

Ce script :
  1. clone le dépôt GitHub (si le dossier n'existe pas encore) ;
  2. se place sur un commit précis du projet (résultats reproductibles) -> tag  perf-v1 ;
  3. installe ses dépendances (+ waitress, serveur web de production) dans le Python actuel ;
  4. ajoute 4 commits « nouvelle version », écrits comme de vrais commits de développeur,
     qui contiennent des régressions de performance réalistes            -> tag  perf-v2 ;
     (la liste exacte est dans ground_truth.json, que l'IA ne voit jamais)
  5. affiche les commandes pour comparer perf-v1 et perf-v2 avec perf-ia.

Utilisation (depuis le dossier perf-ia, environnement .venv activé) :
    python projets-test/bakerydemo/preparer_bakerydemo.py C:\\projets\\bakerydemo
Options : --refaire (recrée la branche et les tags), --sans-installation
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

DEPOT = "https://github.com/wagtail/bakerydemo"
# Commit de référence : Wagtail 8.1 / Django 6.0 (Python 3.12 ou plus) ;
# pour Python 3.10 ou 3.11 : Wagtail 7.2 / Django 5.2.
COMMIT_REF = "890285b" if sys.version_info >= (3, 12) else "5a01dcd"
BRANCHE = "perf-ia-demo"


def git(dossier, *args, check=True):
    r = subprocess.run(["git", "-C", str(dossier), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} a échoué :\n{r.stderr.strip()}")
    return r.stdout.strip()


def lire(f: Path):
    texte = f.read_text(encoding="utf-8")
    nl = "\r\n" if "\r\n" in f.read_bytes().decode("utf-8", "replace") else "\n"
    return texte.replace("\r\n", "\n"), nl


def ecrire(f: Path, texte: str, nl: str):
    f.write_bytes(texte.replace("\n", nl).encode("utf-8"))


def inserer_apres(f: Path, ancre_regex: str, ajout: str):
    texte, nl = lire(f)
    m = re.search(ancre_regex, texte, re.M)
    if not m:
        raise SystemExit(f"Modification impossible : ancre introuvable dans {f}\n  {ancre_regex}")
    texte = texte[:m.end()] + ajout + texte[m.end():]
    ecrire(f, texte, nl)


# --------------------------------------------------------------------------- #
# Les 4 commits de la « nouvelle version »
# --------------------------------------------------------------------------- #
def commit_blog(app: Path):
    """Refonte du gabarit de la liste du blog : le cache de fragment disparaît au passage."""
    f = app / "bakerydemo/templates/blog/blog_index_page.html"
    texte, nl = lire(f)
    nouveau = re.sub(r"^[ \t]*\{% (?:end)?wagtailcache[^%]*%\}[ \t]*\n", "", texte, flags=re.M)
    if nouveau == texte:
        raise SystemExit(f"Modification impossible : pas de cache de fragment dans {f}")
    ecrire(f, nouveau, nl)
    return "Blog : simplification du gabarit de la liste des articles"


def commit_pains(app: Path):
    """Nouvelle fonctionnalité « pains similaires » : plusieurs requêtes par pain (N+1)."""
    inserer_apres(app / "bakerydemo/breads/models.py",
                  r'^    parent_page_types = \["BreadsIndexPage"\]\n', '''
    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        # Pains similaires : ceux qui partagent le plus d'ingrédients avec ce pain
        mes_ingredients = set(self.ingredients.values_list("pk", flat=True))
        similaires = []
        for autre in BreadPage.objects.live().exclude(pk=self.pk):
            communs = mes_ingredients & set(autre.ingredients.values_list("pk", flat=True))
            meme_origine = autre.origin == self.origin
            meme_type = autre.bread_type == self.bread_type
            score = len(communs) + 2 * meme_origine + meme_type
            if score:
                similaires.append((score, autre.title, autre))
        similaires.sort(key=lambda s: (-s[0], s[1]))
        context["pains_similaires"] = [s[2] for s in similaires[:3]]
        return context
''')
    inserer_apres(app / "bakerydemo/templates/breads/bread_page.html", r"\{% endwith %\}\n", '''\
                            {% if pains_similaires %}
                                <p class="bread-detail__meta-title">Pains similaires</p>
                                <ul>
                                    {% for pain in pains_similaires %}
                                        <li><a href="{{ pain.url }}">{{ pain.title }}</a></li>
                                    {% endfor %}
                                </ul>
                            {% endif %}
''')
    return "Pains : affichage des pains similaires (ingrédients, origine, type)"


def commit_boulangeries(app: Path):
    """Numéro de rue extrait de l'adresse : plante quand l'adresse n'a pas de numéro."""
    inserer_apres(app / "bakerydemo/locations/models.py",
                  r'^        context\["google_map_api_key"\] = settings\.GOOGLE_MAP_API_KEY\n', '''\
        # Numéro de rue affiché à côté de la carte (1re ligne de l'adresse, ex. « Laugavegur 36, »)
        premiere_ligne = self.address.splitlines()[0].rstrip(",").strip()
        context["numero_rue"] = int(premiere_ligne.split()[-1])
''')
    return "Boulangeries : numéro de rue affiché à côté de la carte"


def commit_recherche(app: Path):
    """Suggestions de recherche recalculées de façon synchrone toutes les 10 recherches."""
    f = app / "bakerydemo/search/views.py"
    inserer_apres(f, r"^from django\.conf import settings\n",
                  "import re\nfrom collections import Counter\n\n")
    inserer_apres(f, r"^from bakerydemo\.locations\.models import LocationPage\n", '''
_nb_recherches = 0
_suggestions = []


def calculer_suggestions():
    """Mots les plus fréquents des pages publiées, proposés comme suggestions de recherche."""
    compte = Counter()
    for page in Page.objects.live().specific():
        texte = " ".join(str(getattr(page, champ, "") or "") for champ in ("title", "introduction", "body"))
        compte.update(mot.lower() for mot in re.findall(r"\\w{5,}", texte))
    return [mot for mot, _ in compte.most_common(10)]
''')
    inserer_apres(f, r'^    search_query = request\.GET\.get\("q", None\)\n', '''\
    global _nb_recherches, _suggestions
    _nb_recherches += 1
    if _nb_recherches % 10 == 1:   # rafraîchit les suggestions toutes les 10 recherches
        _suggestions = calculer_suggestions()
''')
    return "Recherche : suggestions à partir des mots les plus fréquents du site"


COMMITS = [commit_blog, commit_pains, commit_boulangeries, commit_recherche]


def main():
    p = argparse.ArgumentParser(description="Prépare Wagtail Bakery Demo pour perf-ia")
    p.add_argument("dossier", help="où cloner le projet, ex. C:\\projets\\bakerydemo")
    p.add_argument("--refaire", action="store_true", help="recrée la branche et les tags")
    p.add_argument("--sans-installation", action="store_true", help="ne pas lancer pip install")
    a = p.parse_args()
    app = Path(a.dossier).resolve()

    if not (app / ".git").exists():
        print(f"Clonage de {DEPOT} dans {app} ...")
        r = subprocess.run(["git", "clone", DEPOT, str(app)])
        if r.returncode != 0:
            raise SystemExit("Clonage impossible (connexion à GitHub ?)")
    deja = git(app, "tag", "--list", "perf-v2")
    if deja and not a.refaire:
        print("Déjà préparé (tags perf-v1 et perf-v2 présents). Option --refaire pour recommencer.")
    else:
        if git(app, "status", "--porcelain", "--untracked-files=no"):
            raise SystemExit(f"Le dépôt {app} contient des modifications non commitées : "
                             "annulez-les (git stash) avant de lancer ce script.")
        git(app, "fetch", "--quiet", check=False)
        git(app, "checkout", "--quiet", "-B", BRANCHE, COMMIT_REF)
        git(app, "tag", "-f", "perf-v1")
        if not git(app, "config", "user.email", check=False):
            git(app, "config", "user.name", "Equipe perf-ia")
            git(app, "config", "user.email", "perf-ia@example.com")
        print(f"Référence : commit {COMMIT_REF} du projet  -> tag perf-v1")
        for etape in COMMITS:
            message = etape(app)
            git(app, "commit", "--quiet", "-am", message)
            print(f"   commit : {message}")
        git(app, "tag", "-f", "perf-v2")
        print("Nouvelle version : 4 commits  -> tag perf-v2")

    if not a.sans_installation:
        # Seulement les dépendances nécessaires pour faire tourner le site (requirements/base.txt) :
        # requirements.txt contient aussi des paquets d'hébergement (uwsgi...) qui ne s'installent
        # pas sous Windows. + whitenoise (réglages de production) et waitress (serveur web).
        print("Installation des dépendances du projet (Django, Wagtail, whitenoise, waitress) ...")
        pip = [sys.executable, "-m", "pip", "install", "--quiet", "-r",
               str(app / "requirements" / "base.txt"), "whitenoise", "waitress"]
        if sys.version_info < (3, 12):
            # django-tasks 0.9 (utilisé par Wagtail 7.2) plante avec certaines versions de Python 3.11
            # (« super(type, obj): obj must be an instance... ») : la 0.8.1 n'a pas ce problème.
            pip.append("django-tasks==0.8.1")
        r = subprocess.run(pip)
        if r.returncode != 0:
            # Antivirus ou réseau qui inspecte le HTTPS (CERTIFICATE_VERIFY_FAILED) :
            # on réessaie avec les certificats de Windows (truststore).
            print("Nouvel essai avec les certificats du système (truststore) ...")
            r = subprocess.run(pip[:4] + ["--use-feature=truststore"] + pip[4:])
        if r.returncode != 0:
            raise SystemExit("pip install a échoué (voir les messages ci-dessus)")

    cfg = Path(__file__).resolve().parent / "perf-ia.json"
    gt = Path(__file__).resolve().parent / "ground_truth.json"
    print("\nPrêt. Phase 1, mesurer chaque version avec JMeter :")
    for role, ref in (("v1", "perf-v1"), ("v2", "perf-v2")):
        print(f'  python outil/mesurer.py --config "{cfg}" --projet "{app}" --commit {ref} '
              f'--jtl resultats/bakerydemo/{role}.jtl')
    print("Phase 2, analyser les deux .jtl :")
    print(f'  python outil/perf_ia.py compare --baseline resultats/bakerydemo/v1.jtl '
          f'--candidate resultats/bakerydemo/v2.jtl --ground-truth "{gt}" --out resultats/bakerydemo')
    print("(ou dans l'interface : streamlit run outil/demo/app.py, pages 3 et 4)")
    print("Historique des commits comparés :")
    print("  " + git(app, "log", "--oneline", "perf-v1~1..perf-v2").replace("\n", "\n  "))


if __name__ == "__main__":
    main()

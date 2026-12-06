Application : Wagtail Bakery Demo (https://github.com/wagtail/bakerydemo), site de démonstration officiel
du CMS Wagtail (Python, Django, base SQLite, serveur waitress). Site d'une chaîne de boulangeries islandaises.
- / : page d'accueil (contenus mis en avant).
- /blog/ : liste des articles (cartes avec image, auteurs) ; /blog/{article}/ : un article.
- /breads/ : liste paginée des pains ; /breads/{pain}/ : fiche d'un pain (origine, type, ingrédients).
- /locations/ : liste des boulangeries ; /locations/{boulangerie}/ : fiche (adresse, horaires, carte).
- /recipes/{recette}/ : une recette ; /gallery/, /about/ : pages de contenu.
- /search/?q= : recherche plein texte dans la base (moteur de recherche de Wagtail).
- /api/v2/pages/, /api/v2/images/ : API REST de Wagtail (JSON).
Changements annoncés dans la nouvelle version (4 commits) : simplification du gabarit de la liste
du blog ; affichage des pains similaires sur les fiches pains ; numéro de rue affiché sur les fiches
boulangeries ; suggestions de recherche calculées à partir des mots les plus fréquents du site.

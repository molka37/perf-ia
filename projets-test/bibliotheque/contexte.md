Application : API REST de gestion de bibliothèque (Python, FastAPI).
- /api/livres : liste paginée du catalogue (5 000 livres).
- /api/livres/{id} et /api/membres/{id} : lecture d'une fiche par identifiant.
- /api/recherche : recherche de livres par auteur.
- /api/statistiques : tableau de bord (nombre de livres, disponibilité), normalement mis en cache.
- /api/emprunts (POST) : enregistre un emprunt ; utilise un verrou en base de données.
Changements annoncés dans la nouvelle version : refonte du module de recherche, nettoyage du
code des statistiques, nouvelle gestion des emprunts concurrents.

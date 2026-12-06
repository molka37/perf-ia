Application : Flaskr, le blog du tutoriel officiel de Flask (Python, Flask, SQLite, pages HTML).
- GET / : page d'accueil, liste de tous les articles (environ 200) avec leur auteur.
- GET /auth/login, GET /auth/register : formulaires de connexion et d'inscription (pages simples).
- POST /auth/register, POST /auth/login : création du compte et connexion (une fois par utilisateur,
  au début du test ; le mot de passe est haché, opération volontairement lente).
- GET /create : formulaire de rédaction, réservé aux utilisateurs connectés.
- POST /create : enregistre un nouvel article (écriture SQLite), puis redirige vers l'accueil.
Serveur de développement Flask, même machine que JMeter : quelques millisecondes de bruit sont normales.
Changements annoncés dans la nouvelle version : réécriture de la lecture des articles, notification
des abonnés lors d'une publication, reprise des brouillons dans le formulaire de rédaction.

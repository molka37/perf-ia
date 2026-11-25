"""
Lecture du fichier .env (à la racine du dépôt) : configuration locale du modèle d'IA et de JMeter,
pour ne pas retaper les variables à chaque terminal.

  - .env est dans .gitignore : il n'est JAMAIS envoyé sur GitHub (il contient la clé d'API).
  - modèle à copier : .env.exemple
  - une variable déjà définie dans le terminal (ou par la CI) est prioritaire sur le fichier.
"""
import os
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / ".env"


def charger_env(fichier: Path = FICHIER) -> None:
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        cle, valeur = cle.strip(), valeur.strip()
        if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in "\"'":
            valeur = valeur[1:-1]
        if cle and valeur:
            os.environ.setdefault(cle, valeur)

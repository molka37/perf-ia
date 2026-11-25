"""
API Bibliothèque v2 : NOUVELLE VERSION avec 3 RÉGRESSIONS injectées (B1 à B3, voir ../ground_truth.json).
Système sous test du projet perf-ia (sujet 11).

Lancement (depuis ce dossier) :
  python -m uvicorn main:app --port 9002
"""
import os
import random
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

VERSION = "v2"
app = FastAPI(title=f"Bibliothèque {VERSION}", version=VERSION)

rnd = random.Random(7)
LIVRES = {i: {"id": i, "titre": f"Livre {i}", "auteur": f"Auteur {i % 120}",
              "annee": rnd.randint(1950, 2026), "disponible": rnd.random() > 0.3}
          for i in range(1, 5001)}
MEMBRES = {i: {"id": i, "nom": f"Membre {i}", "emprunts": rnd.randint(0, 40)} for i in range(1, 801)}


def io(ms):  # latence d'entrée/sortie simulée (base de données, réseau)
    time.sleep(max(0.0, random.gauss(ms, ms * 0.2)) / 1000)


@app.get("/api/health")
def health():
    return {"ok": True, "version": VERSION}


@app.get("/api/livres")
def lister_livres(page: int = 1, taille: int = 20):
    io(3)
    ids = list(LIVRES)[(page - 1) * taille: page * taille]
    return [LIVRES[i] for i in ids]


@app.get("/api/livres/{livre_id}")
def livre(livre_id: int):
    io(2)
    if livre_id not in LIVRES:
        raise HTTPException(404)
    return LIVRES[livre_id]


@app.get("/api/recherche")
def recherche(auteur: str = "Auteur 7"):
    io(4)
    # RÉGRESSION B1 : la recherche parcourt tout le catalogue en Python au lieu d'utiliser un index
    res = [l for l in LIVRES.values() if l["auteur"] == auteur]
    io(25)
    return res[:20]


@app.get("/api/membres/{membre_id}")
def membre(membre_id: int):
    io(2)
    if membre_id not in MEMBRES:
        raise HTTPException(404)
    return MEMBRES[membre_id]


@app.get("/api/statistiques")
def statistiques():
    # RÉGRESSION B2 : statistiques recalculées à chaque appel (cache supprimé)
    io(40)
    return {"livres": len(LIVRES), "disponibles": sum(l["disponible"] for l in LIVRES.values())}


class Emprunt(BaseModel):
    membre_id: int
    livre_id: int


@app.post("/api/emprunts")
def emprunter(e: Emprunt):
    io(5)
    if random.random() < 0.08:
        # RÉGRESSION B3 : verrou de base de données trop court -> 8 % d'erreurs 503
        return JSONResponse(status_code=503, content={"erreur": "verrou indisponible"})
    return {"statut": "emprunté", "membre": e.membre_id, "livre": e.livre_id}

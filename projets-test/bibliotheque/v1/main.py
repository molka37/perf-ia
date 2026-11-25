"""
API Bibliothèque v1 : VERSION DE RÉFÉRENCE.
Système sous test du projet perf-ia (sujet 11).

Lancement (depuis ce dossier) :
  python -m uvicorn main:app --port 9001
"""
import os
import random
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

VERSION = "v1"
app = FastAPI(title=f"Bibliothèque {VERSION}", version=VERSION)

rnd = random.Random(7)
LIVRES = {i: {"id": i, "titre": f"Livre {i}", "auteur": f"Auteur {i % 120}",
              "annee": rnd.randint(1950, 2026), "disponible": rnd.random() > 0.3}
          for i in range(1, 5001)}
MEMBRES = {i: {"id": i, "nom": f"Membre {i}", "emprunts": rnd.randint(0, 40)} for i in range(1, 801)}
_cache_stats = {}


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
    return [l for l in list(LIVRES.values())[:500] if l["auteur"] == auteur][:20]


@app.get("/api/membres/{membre_id}")
def membre(membre_id: int):
    io(2)
    if membre_id not in MEMBRES:
        raise HTTPException(404)
    return MEMBRES[membre_id]


@app.get("/api/statistiques")
def statistiques():
    if "stats" in _cache_stats:
        return _cache_stats["stats"]
    io(40)
    stats = {"livres": len(LIVRES), "disponibles": sum(l["disponible"] for l in LIVRES.values())}
    _cache_stats["stats"] = stats
    return stats


class Emprunt(BaseModel):
    membre_id: int
    livre_id: int


@app.post("/api/emprunts")
def emprunter(e: Emprunt):
    io(5)
    return {"statut": "emprunté", "membre": e.membre_id, "livre": e.livre_id}

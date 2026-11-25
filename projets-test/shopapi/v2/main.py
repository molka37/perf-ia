"""
ShopAPI v2 : NOUVELLE VERSION qui contient 5 RÉGRESSIONS DE PERFORMANCE injectées
volontairement (liste exacte : ../ground_truth.json, jamais montrée à l'IA).
Système sous test du projet perf-ia (sujet 11).

Lancement (depuis ce dossier) :
  python -m uvicorn main:app --port 8002

Pour voir exactement ce qui change par rapport à la v1 :
  git diff --no-index ../v1/main.py main.py
"""
import os
import random
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

VERSION = "v2"
DB_LATENCY_MS = float(os.getenv("DB_LATENCY_MS", "2"))
# Un fichier de base par processus : deux instances ne se gênent jamais
DB_PATH = Path(os.getenv("DB_PATH", Path(tempfile.gettempdir()) / f"shopapi_{VERSION}_{os.getpid()}.db"))

app = FastAPI(title=f"ShopAPI {VERSION}", version=VERSION)


# --------------------------------------------------------------------------- #
# Base de données (SQLite) + latence réseau simulée
# --------------------------------------------------------------------------- #
CATEGORIES = ["Informatique", "Téléphonie", "Maison", "Sport", "Livres",
              "Jeux", "Mode", "Beauté"]


def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed: int = 42):
    """Crée une base de démonstration déterministe (mêmes données dans toutes les versions)."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    rnd = random.Random(seed)
    conn = _connect()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, email TEXT, city TEXT);
        CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, category TEXT,
                              price REAL, stock INTEGER);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER, created_at TEXT,
                            status TEXT);
        CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER,
                                 product_id INTEGER, quantity INTEGER, unit_price REAL);
        CREATE INDEX idx_orders_user ON orders(user_id);
        CREATE INDEX idx_items_order ON order_items(order_id);
        CREATE INDEX idx_products_name ON products(name);
    """)
    cities = ["Tunis", "Sfax", "Sousse", "Nabeul", "Bizerte", "Monastir"]
    c.executemany("INSERT INTO users VALUES(?,?,?,?)",
                  [(i, f"Client {i}", f"client{i}@mail.tn", rnd.choice(cities))
                   for i in range(1, 201)])
    c.executemany("INSERT INTO products VALUES(?,?,?,?,?)",
                  [(i, f"Produit {i:04d}", rnd.choice(CATEGORIES),
                    round(rnd.uniform(5, 2500), 2), rnd.randint(0, 500))
                   for i in range(1, 2001)])
    order_id, item_id = 1, 1
    orders, items = [], []
    for user in range(1, 201):
        for _ in range(rnd.randint(15, 30)):
            orders.append((order_id, user, f"2026-{rnd.randint(1, 10):02d}-"
                           f"{rnd.randint(1, 28):02d}", rnd.choice(["payée", "livrée", "en cours"])))
            for _ in range(rnd.randint(1, 4)):
                items.append((item_id, order_id, rnd.randint(1, 2000),
                              rnd.randint(1, 3), round(rnd.uniform(5, 2500), 2)))
                item_id += 1
            order_id += 1
    c.executemany("INSERT INTO orders VALUES(?,?,?,?)", orders)
    c.executemany("INSERT INTO order_items VALUES(?,?,?,?,?)", items)
    conn.commit()
    conn.close()


_local = threading.local()


def db():
    if not hasattr(_local, "conn"):
        _local.conn = _connect()
    return _local.conn


def query(sql: str, params=()):
    """Exécute une requête SQL en ajoutant la latence réseau simulée."""
    time.sleep(max(0.0, random.gauss(DB_LATENCY_MS, DB_LATENCY_MS * 0.2)) / 1000)
    return [dict(r) for r in db().execute(sql, params).fetchall()]


@app.on_event("startup")
def _startup():
    init_db()


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.get("/categories")
def categories():
    return query("SELECT category, COUNT(*) AS n FROM products GROUP BY category")


@app.get("/search")
def search(q: str = "Produit 01"):
    # Recherche par préfixe (indexée)
    return query("SELECT id, name, price FROM products WHERE name >= ? AND name < ? LIMIT 20",
                 (q, q + "\uffff"))


class CheckoutRequest(BaseModel):
    user_id: int
    product_id: int
    quantity: int = 1


@app.get("/products")
def list_products(page: int = 1, size: int = 20):
    rows = query("SELECT id, name, category, price FROM products ORDER BY id LIMIT ? OFFSET ?",
                 (size, (page - 1) * size))
    # RÉGRESSION R4 (latence de queue) : recalcul SYNCHRONE du cache des recommandations
    # pour ~3 % des requêtes -> la médiane et le p95 bougent peu, mais le p99 explose.
    if random.random() < 0.03:
        time.sleep(random.uniform(0.25, 0.40))
    return {"page": page, "items": rows}


@app.get("/products/{product_id}")
def get_product(product_id: int):
    # RÉGRESSION R2 : le cache des fiches produit a été supprimé lors d'un refactoring ;
    # chaque appel interroge la base (3 requêtes : produit, produits liés, avis).
    rows = query("SELECT * FROM products WHERE id = ?", (product_id,))
    if not rows:
        raise HTTPException(404, "Produit introuvable")
    product = rows[0]
    product["related"] = query(
        "SELECT id, name FROM products WHERE category = ? AND id != ? LIMIT 5",
        (product["category"], product_id))
    product["avis"] = query(
        "SELECT COUNT(*) AS nb_commandes FROM order_items WHERE product_id = ?", (product_id,))[0]
    return product


@app.get("/users/{user_id}")
def get_user(user_id: int):
    rows = query("SELECT * FROM users WHERE id = ?", (user_id,))
    if not rows:
        raise HTTPException(404, "Utilisateur introuvable")
    # RÉGRESSION R5 : journal d'audit écrit de façon synchrone à chaque consultation
    time.sleep(max(0.0, random.gauss(0.030, 0.008)))
    return rows[0]


@app.get("/orders/{user_id}")
def get_orders(user_id: int):
    # RÉGRESSION R1 : problème « N+1 requêtes » : 1 requête pour les commandes,
    # puis 1 requête PAR commande pour ses articles (au lieu d'une jointure).
    orders = query("SELECT id, created_at, status FROM orders WHERE user_id = ? ORDER BY id",
                   (user_id,))
    for o in orders:
        o["items"] = query("SELECT product_id, quantity, unit_price FROM order_items "
                           "WHERE order_id = ?", (o["id"],))
    return orders


@app.post("/checkout")
def checkout(req: CheckoutRequest):
    product = query("SELECT id, price, stock FROM products WHERE id = ?", (req.product_id,))
    if not product:
        raise HTTPException(404, "Produit introuvable")
    time.sleep(max(0.0, random.gauss(0.015, 0.003)))   # appel au service de paiement
    # RÉGRESSION R3 : nouveau client de paiement avec un timeout trop court
    # -> ~3 % des paiements échouent en HTTP 500.
    if random.random() < 0.03:
        return JSONResponse(status_code=500, content={"error": "Payment gateway timeout"})
    total = round(product[0]["price"] * req.quantity, 2)
    return {"status": "confirmed", "total": total, "version": VERSION}
